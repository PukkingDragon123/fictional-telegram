"""An old book's wear: real changes to the shape of its leaves and boards, not a texture laid on top.

    leaf_damage(variant)            masks for one leaf shape (right-page orientation: gutter at x = 0,
                                    fore-edge at the right): torn and dog-eared corners, short tears in
                                    from the edge, nibbled spots, and the old mends (paper tape, stitches)
    worn_page(base, side, variant)  a page sheet with that shape cut into it, its torn edges rimmed with
                                    pale fibre, toned tan and foxed near its edges and gutter only (the
                                    text area is left clean). Returns (RGBA, under-leaf RGBA, hole rects)
    MARGIN_SAFE                     where damage may go (everything else is text, cards, plates, links)

Every shape keeps to the margins: the outer edge beyond x = 246 (and there only between the cloth tabs
or above and below them), the top 6 rows and the bottom 7 rows, never the gutter.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import recipe_book_paint as P

W, H = 268, 296
TAB_GAPS = [(58, 66), (112, 120), (166, 174), (220, 228)]     # rows between the section tabs on the fore-edge


def _poly(pts, w=W, h=H):
    im = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(im).polygon([(x * 2, y * 2) for x, y in pts], fill=255)
    return np.array(im, np.float32).reshape(h, 2, w, 2).mean((1, 3)) > 127


def _ragged(p0, p1, rng, amp=1.1, step=1.2):
    """A torn line between two points: it wanders off the straight in small fibrous jags."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    n = max(2, int(L / step))
    nrm = np.array([-d[1], d[0]]) / max(1e-6, L)
    out, walk = [], 0.0
    for i in range(n + 1):
        u = i / n
        walk = walk * 0.6 + rng.gauss(0, amp)
        env = math.sin(u * math.pi) ** 0.5
        out.append(tuple(p0 + d * u + nrm * walk * env))
    return out


def _corner_tear(rng, corner, a, b):
    """The corner torn off along a ragged line meeting the two edges a and b px from the corner."""
    if corner == 'tr':
        p0, p1, c = (W - 1 - a, -1), (W, b), [(W + 2, -2)]
    else:
        p0, p1, c = (W, H - 1 - b), (W - 1 - a, H), [(W + 2, H + 2)]
    line = _ragged(p0, p1, rng, 1.0)
    return _poly(line + c)


def _edge_tear(rng, edge, at, depth, width=2.6, lean=0.0):
    """A short tear in from an edge: a narrow ragged wedge, widest where it opens at the edge."""
    pts_l, pts_r = [], []
    n = max(4, int(depth / 1.2))
    for i in range(n + 1):
        u = i / n
        wv = width * (1 - u) ** 1.3 / 2 + 0.15
        c = depth * u
        j = rng.gauss(0, 0.35)
        pts_l.append((c, -wv + j + lean * c))
        pts_r.append((c, wv + j * 0.5 + lean * c))
    poly = pts_l + pts_r[::-1]
    if edge == 'fore':
        poly = [(W + 1 - x, at + y) for x, y in poly]
        poly = [(W + 2, poly[0][1])] + poly + [(W + 2, poly[-1][1])]
    elif edge == 'top':
        poly = [(at + y, -1 + x) for x, y in poly]
        poly = [(poly[0][0], -3)] + poly + [(poly[-1][0], -3)]
    else:
        poly = [(at + y, H - x) for x, y in poly]
        poly = [(poly[0][0], H + 2)] + poly + [(poly[-1][0], H + 2)]
    return _poly(poly)


def _nibble(rng, edge, at, n=3):
    """Small bites out of the edge (mice, long ago): overlapping scallops with ragged rims."""
    X, Y = P.grid(W, H)
    m = np.zeros((H, W), bool)
    for k in range(n):
        r = rng.uniform(1.6, 2.8)
        o = at + k * rng.uniform(2.4, 3.6)
        if edge == 'fore':
            cx, cy = W - 0.5 + rng.uniform(-0.4, 0.8), o
        elif edge == 'top':
            cx, cy = o, -0.5 + rng.uniform(-0.4, 0.6)
        else:
            cx, cy = o, H - 0.5 + rng.uniform(-0.6, 0.4)
        m |= np.hypot(X - cx, Y - cy) < r
    fr = P.vnoise(W, H, 1.0, rng, 1)
    m |= P.dilate(m, 1, diag=False) & (fr > 0.35)
    return m


def _dog_ear(corner, leg):
    """A corner folded over: the corner beyond the fold is gone from the face; the flap (its back) lies
    on the page, a mirror of the corner across the fold."""
    if corner == 'tr':
        A, B, Cn = (W - 1 - leg, 0), (W - 1, leg), (W - 1, 0)
        Cp = (W - 1 - leg, leg)
    else:
        A, B, Cn = (W - 1 - leg, H - 1), (W - 1, H - 1 - leg), (W - 1, H - 1)
        Cp = (W - 1 - leg, H - 1 - leg)
    hole = _poly([(A[0] + 0.5, A[1] - 2 if corner == 'tr' else A[1] + 2), (A[0] + 0.5, A[1]), (B[0], B[1] + 0.5 if corner == 'tr' else B[1] - 0.5), (W + 2, B[1]), (W + 2, -2 if corner == 'tr' else H + 2)])
    flap = _poly([A, B, Cp]) & ~hole
    crease = np.zeros((H, W), bool)
    for i in range(leg + 1):
        x = A[0] + i
        y = A[1] + i if corner == 'tr' else A[1] - i
        if 0 <= x < W and 0 <= y < H:
            crease[y, x] = True
    return hole, flap, crease


# the leaf shapes: each its own mix of damage, all in the margins
def leaf_damage(variant):
    rng = random.Random(9100 + variant * 37)
    hole = np.zeros((H, W), bool)
    flap = np.zeros((H, W), bool)
    crease = np.zeros((H, W), bool)
    tape, stitches, mend_tear = None, [], None
    if variant == 0:
        hole |= _corner_tear(rng, 'tr', 34, 27)
        hole |= _edge_tear(rng, 'bottom', 186, 8, 2.8, lean=0.15)
        hole |= _edge_tear(rng, 'fore', 116, 16, 3.0, lean=-0.06)
        hole |= _nibble(rng, 'top', 92, 3)
    elif variant == 1:
        h, f, c = _dog_ear('br', 21)
        hole |= h
        flap |= f
        crease |= c
        hole |= _edge_tear(rng, 'fore', 61, 15, 3.4, lean=0.1)
        hole |= _nibble(rng, 'top', 150, 3)
        hole |= _edge_tear(rng, 'top', 214, 6, 2.4, lean=0.2)
    elif variant == 2:
        h, f, c = _dog_ear('tr', 19)
        hole |= h
        flap |= f
        crease |= c
        hole |= _corner_tear(rng, 'br', 24, 19)
        hole |= _edge_tear(rng, 'fore', 222, 13, 2.8, lean=-0.2)
        hole |= _nibble(rng, 'bottom', 58, 4)
    elif variant == 3:
        hole |= _nibble(rng, 'fore', 166, 3)
        hole |= _edge_tear(rng, 'fore', 113, 17, 3.6, lean=0.06)
        hole |= _edge_tear(rng, 'bottom', 210, 7, 3.0, lean=-0.3)
        # the top outer corner worn round with handling
        X, Y = P.grid(W, H)
        r = 12.0
        hole |= (X > W - 1 - r) & (Y < r) & (np.hypot(X - (W - 1 - r), Y - r) > r + 0.6 * P.vnoise(W, H, 1.2, rng, 1))
        hole |= _nibble(rng, 'top', 60, 2)
    elif variant == 4:
        # an old tear in the outer edge, mended long ago with a strip of paper tape
        mend_tear = _edge_tear(rng, 'fore', 168, 17, 2.6, lean=0.25)
        hole |= mend_tear
        tape = (W - 13, 159, 15, 19, -8)
        hole |= _corner_tear(rng, 'br', 20, 15)
        hole |= _nibble(rng, 'top', 120, 3)
    elif variant == 5:
        # a tear up from the foot, sewn shut with stitches of linen thread
        mend_tear = _edge_tear(rng, 'bottom', 206, 8, 1.6, lean=0.25)
        hole |= mend_tear
        stitches = [(206 + 0.25 * d, H - d) for d in (2.6, 6.2)]
        h, f, c = _dog_ear('tr', 16)
        hole |= h
        flap |= f
        crease |= c
        hole |= _edge_tear(rng, 'fore', 59, 12, 2.8, lean=-0.1)
    return dict(hole=hole, flap=flap, crease=crease, tape=tape, stitches=stitches, mend=mend_tear)


# --------------------------------------------------------------------- the leaves' shapes, by leaf
def _smooth1d(n, rng, scales=((90, 1.0), (40, 0.55), (17, 0.25))):
    """A smooth wandering line in [-1, 1]: a few octaves of value noise along an edge."""
    out = np.zeros(n)
    for sc, amp in scales:
        k = int(n / sc) + 3
        pts = np.array([rng.uniform(-1, 1) for _ in range(k)])
        x = np.arange(n) / sc
        i = np.floor(x).astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        out += amp * (pts[i] * (1 - f) + pts[i + 1] * f)
    return out / sum(a for _, a in scales)


def _edge_profile(n, rng, lo, hi, runs=3, keep=None):
    """How far a worn edge has been eaten back, along its length: a long, uneven wave (lo..hi px) with a
    few runs where it was rubbed deeper, and the odd fibre jag. keep: (a, b) ranges left whole."""
    w = (_smooth1d(n, rng) + 1) / 2
    d = lo + (hi - lo) * 0.6 * w
    for _ in range(runs):
        c, L, dp = rng.uniform(0, n), rng.uniform(18, 60), rng.uniform(1.2, 2.6)
        x = np.arange(n)
        env = np.clip(1 - np.abs(x - c) / (L / 2), 0, 1)
        d += dp * env ** 0.6
    j = np.array([rng.random() for _ in range(n)])
    d += (j > 0.86) * 0.9 - (j < 0.06) * 0.6
    d = np.clip(d, 0, hi + 0.8)
    for a, b in (keep or []):
        a, b = max(0, int(a)), min(n, int(b))
        d[a:b] = 0
    return d


def _wave(rng, keep_fore=()):
    """The whole outer silhouette worn: fore-edge and foot unevenly eaten back (2..5 px in long runs),
    the head a little, the two outer corners rubbed round. The gutter is bound, so untouched."""
    X, Y = P.grid(W, H)
    fore = _edge_profile(H, rng, 1.0, 4.6, 3, keep_fore)
    foot = _edge_profile(W, rng, 1.0, 4.4, 3)
    head = _edge_profile(W, rng, 0.2, 2.0, 2)
    foot[:6] = np.minimum(foot[:6], 1.0)
    head[:6] = np.minimum(head[:6], 0.6)
    fy, fx, hx = fore[Y.astype(int)], foot[X.astype(int)], head[X.astype(int)]
    m = ((fy > 0.3) & (X > W - 1 - fy)) | ((fx > 0.3) & (Y > H - 1 - fx)) | ((hx > 0.5) & (Y < hx - 0.4))
    for (cx, cy, r) in ((W - 1 - 7, 7, 7.5), (W - 1 - 6, H - 1 - 6, 6.5)):
        m |= ((X - cx) * np.sign(cx - W / 2) > 0) & ((Y - cy) * np.sign(cy - H / 2) > 0) & (np.hypot(X - cx, Y - cy) > r)
    return m


def _rip_corner(rng, a, b):
    """The bottom outer corner ripped away: a long ragged diagonal bowing a little, torn in jags."""
    p0, p1 = (W - 1 - a, H + 1), (W + 1, H - 1 - b)
    mid = ((p0[0] + p1[0]) / 2 - 0.12 * min(a, b), (p0[1] + p1[1]) / 2 - 0.1 * min(a, b))
    line = _ragged(p0, mid, rng, 1.6, 1.0) + _ragged(mid, p1, rng, 1.6, 1.0)[1:]
    return _poly(line + [(W + 3, H + 3)])


def _long_tear(rng, at, length, lean):
    """A long tear up from the foot: a ragged wedge (its two sides a little out of step), and the outer
    lip by the foot curled up off the page. Returns (hole, curl, bend)."""
    pts_l, pts_r = [], []
    n = int(length / 1.1)
    for i in range(n + 1):
        u = i / n
        wv = 10.0 * (1 - u) ** 1.1 / 2 + 0.25
        c = length * u
        j = rng.gauss(0, 0.45)
        pts_l.append((at - wv + j + lean * c, H - c))
        pts_r.append((at + wv + j * 0.5 + lean * c, H - c))
    hole = _poly([(pts_l[0][0], H + 3)] + pts_l + pts_r[::-1] + [(pts_r[0][0], H + 3)])
    # the inner side stands a little higher: its foot was torn back a step
    X, Y = P.grid(W, H)
    hole |= (X > at - 15) & (X < at) & (Y > H - 3.2 - 0.8 * np.sin((X - at) / 15 * math.pi))
    # the outer lip: the paper beside the tear for the bottom 14 px, curled toward us. What it uncovered
    # shows the leaf beneath; the curl itself is drawn as the leaf's back, narrower, lifted off the foot
    lip_h = 21
    lip = _poly([(at + 3.0, H - lip_h), (at + 15.0, H + 2), (at + 2.0, H + 2)])
    curl = _poly([(at + 3.4, H - lip_h + 2.0), (at + 11.4, H - 5.5), (at + 4.4, H - 3.4)])
    bend = np.zeros((H, W), bool)
    for t in np.linspace(0, 1, 30):
        x, y = at + 3.4 + (11.4 - 3.4) * t, H - lip_h + 2.0 + (lip_h - 7.5) * t
        bend[int(round(y)), int(round(x))] = True
    return hole | lip, curl & ~bend, bend


def _chunk(rng, y0, y1, depth):
    """A piece torn out of the fore-edge: a ragged bay, deepest off-centre."""
    pts = [(W + 2, y0 - 1)]
    n = int((y1 - y0) / 1.2)
    walk = 0.0
    for i in range(n + 1):
        u = i / n
        walk = walk * 0.55 + rng.gauss(0, 0.9)
        dd = depth * math.sin(math.pi * u) ** 0.7 * (0.75 + 0.35 * math.sin(math.pi * u * 1.7 + 0.4))
        pts.append((W - 1 - dd + walk, y0 + (y1 - y0) * u))
    pts.append((W + 2, y1 + 1))
    return _poly(pts)


def _crease_lines(pts, rng):
    """A soft fold across the sheet: a dark line, the lit lip beside it (toward the lamp), both broken
    here and there where the fold lies flat."""
    q = P.resample(np.array(pts, float), 0.5)
    dark = np.zeros((H, W), bool)
    lite = np.zeros((H, W), bool)
    gap = 0
    for i, (x, y) in enumerate(q):
        if gap > 0:
            gap -= 1
            continue
        if rng.random() < 0.025:
            gap = rng.randint(2, 5)
        xi, yi = int(round(x)), int(round(y))
        if 1 <= xi < W - 1 and 1 <= yi < H - 1:
            dark[yi, xi] = True
            lite[yi - 1, xi - 1] = True
    lite &= ~dark
    return dark, lite


def leaf_wear(spec):
    """One leaf's damage, from its spec (right-page orientation): one big piece, a medium one or two, the
    worn silhouette, a crease or two."""
    rng = random.Random(9500 + spec['seed'] * 41)
    hole = np.zeros((H, W), bool)
    flap = np.zeros((H, W), bool)
    crease = np.zeros((H, W), bool)
    curl = np.zeros((H, W), bool)
    bend = np.zeros((H, W), bool)
    tape, stitches, mend_tear = None, [], None
    keep = [spec['tab']] if spec.get('tab') else []
    big = spec.get('big')
    if big:
        kind = big[0]
        if kind == 'corner':
            hole |= _rip_corner(rng, big[1], big[2])
        elif kind == 'tear':
            h, c, b = _long_tear(rng, big[1], big[2], big[3])
            hole |= h
            curl |= c
            bend |= b
        elif kind == 'dogear':
            h, f, c = _dog_ear('br', big[1])
            hole |= h
            flap |= f
            crease |= c
        elif kind == 'chunk':
            hole |= _chunk(rng, big[1], big[2], big[3])
    for med in spec.get('med', []):
        kind = med[0]
        if kind == 'fore':
            hole |= _edge_tear(rng, 'fore', med[1], med[2], 3.2, lean=med[3] if len(med) > 3 else 0.05)
        elif kind == 'foot':
            hole |= _edge_tear(rng, 'bottom', med[1], med[2], 3.0, lean=med[3] if len(med) > 3 else -0.2)
        elif kind == 'top':
            hole |= _edge_tear(rng, 'top', med[1], med[2], 2.6, lean=0.2)
        elif kind == 'trc':
            hole |= _corner_tear(rng, 'tr', med[1], med[2])
        elif kind == 'brc':
            hole |= _corner_tear(rng, 'br', med[1], med[2])
        elif kind == 'topdog':
            h, f, c = _dog_ear('tr', med[1])
            hole |= h
            flap |= f
            crease |= c
        elif kind == 'nib':
            hole |= _nibble(rng, med[1], med[2], med[3] if len(med) > 3 else 3)
        elif kind == 'tape':
            mend_tear = _edge_tear(rng, 'fore', med[1], 17, 2.6, lean=0.25)
            hole |= mend_tear
            tape = (W - 13, med[1] - 9, 15, 19, -8)
        elif kind == 'stitch':
            mend_tear = _edge_tear(rng, 'bottom', med[1], 9, 1.6, lean=0.25)
            hole |= mend_tear
            stitches = [(med[1] + 0.25 * d, H - d) for d in (2.6, 6.4)]
    wave = _wave(rng, keep)
    if spec.get('tab'):
        a, b = spec['tab']
        hole[int(a):int(b), W - 8:] = False
        flap[int(a):int(b), W - 8:] = False
    folds = [_crease_lines(c, rng) for c in spec.get('creases', [])]
    return dict(hole=hole, flap=flap, crease=crease, tape=tape, stitches=stitches, mend=mend_tear, curl=curl, bend=bend,
                wave=wave & ~flap, folds=folds)


def _mirror(d):
    o = dict(d)
    for k in ('hole', 'flap', 'crease', 'mend', 'curl', 'bend', 'wave'):
        if o.get(k) is not None:
            o[k] = o[k][:, ::-1].copy()
    if o.get('folds'):
        o['folds'] = [(dk[:, ::-1].copy(), lt[:, ::-1].copy()) for dk, lt in o['folds']]
    if o.get('tape'):
        x, y, w, h, ang = o['tape']
        o['tape'] = (W - x - w, y, w, h, -ang)
    o['stitches'] = [(W - 1 - x, y) for x, y in o['stitches']]
    return o


def _depth(m, n):
    """How far each pixel of m lies inside it (counted in erosions, capped at n)."""
    d = np.zeros(m.shape, np.float32)
    cur = m.copy()
    for k in range(n):
        d[cur] += 1
        cur = P.erode(cur, 1)
        if not cur.any():
            break
    d[cur] = n + 6
    return d


def _components(m):
    """Bounding rects [x0, y0, x1, y1) of the 8-connected parts of a (sparse) mask."""
    seen = np.zeros(m.shape, bool)
    ys, xs = np.nonzero(m)
    rects = []
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        st = [(y0, x0)]
        seen[y0, x0] = True
        bx0 = bx1 = x0
        by0 = by1 = y0
        while st:
            y, x = st.pop()
            bx0, bx1, by0, by1 = min(bx0, x), max(bx1, x), min(by0, y), max(by1, y)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        st.append((yy, xx))
        rects.append([int(bx0), int(by0), int(bx1) + 1, int(by1) + 1])
    return rects


def _tone_and_fox(a, side, rng, alpha):
    """Tan toning creeping in from the edges and the gutter, and a few small foxing spots there.
    Nothing in the text area."""
    X, Y = P.grid(W, H)
    gx = (W - X) if side == 'L' else X
    fx = X if side == 'L' else (W - 1 - X)
    edge = np.minimum(np.minimum(fx, Y), H - 1 - Y)
    # the toning follows the sheet's actual edge (torn corners included)
    d_edge = _depth(alpha, 14)
    d = np.minimum(d_edge, np.where(gx < 30, gx + 6, 99))
    n1 = P.vnoise(W, H, 5, rng, 2)
    n2 = P.vnoise(W, H, 2.0, rng, 1)
    band1 = (d < 6.5 + 3.5 * n1 + 1.2 * n2) & alpha
    band2 = (d < 2.6 + 1.6 * n1 + 0.8 * n2) & alpha
    gut = (gx < 5 + 2 * n1) & alpha
    P.shift_ramp(a, band1 | gut, -1)
    P.shift_ramp(a, band2, -1)
    # a warm tan cast (not just darker): lift red in the toned band a touch
    tan = band1 & ~band2
    a[tan, 0] = np.clip(a[tan, 0].astype(int) + 4, 0, 255)
    a[tan, 2] = np.clip(a[tan, 2].astype(int) - 6, 0, 255)
    # foxing: 6..10 small rust spots, all in the margins
    n = rng.randint(6, 10)
    for _ in range(n):
        for _try in range(30):
            if rng.random() < 0.65:
                x = rng.uniform(2, 18) if (side == 'L') else rng.uniform(W - 19, W - 3)
                y = rng.uniform(8, H - 8)
                if rng.random() < 0.35:
                    x = rng.uniform(30, W - 30)
                    y = rng.uniform(2, 6) if rng.random() < 0.5 else rng.uniform(H - 7, H - 2)
            else:
                x = (W - rng.uniform(2, 14)) if side == 'L' else rng.uniform(2, 14)      # by the gutter
                y = rng.uniform(10, H - 10)
            ix, iy = int(x), int(y)
            if alpha[iy, ix] and d_edge[iy, ix] > 1.5:
                break
        r = rng.choice((0.6, 0.8, 1.0, 1.2, 1.5))
        core = (np.hypot(X - x, Y - y) < r)
        halo = (np.hypot(X - x, Y - y) < r + 1.6) & ~core & ((X.astype(int) + Y.astype(int)) % 2 == 0)
        P.shift_ramp(a, halo & alpha, -1)
        P.put(a, core & alpha, P.C('fox', rng.choice((1, 2, 2, 3))))
        for _ in range(rng.randint(0, 2)):
            sx, sy = int(x + rng.uniform(-3, 3)), int(y + rng.uniform(-3, 3))
            if 0 <= sx < W and 0 <= sy < H and alpha[sy, sx]:
                a[sy, sx, :3] = P.C('fox', rng.choice((2, 3)))


def worn_page(base, side, variant, under_base=None):
    """base: a clean page sheet (RGBA, PAGE_W x PAGE_H) for `side`. Returns (page, under, holes)."""
    rng = random.Random(7300 + variant * 11 + (0 if side == 'R' else 1))
    d = leaf_damage(variant)
    if side == 'L':
        d = _mirror(d)
    a = base.copy()
    alpha0 = a[..., 3] > 0
    hole = d['hole'] & alpha0
    # tape covers its piece of the tear: the paper there is held (and shows through the tape)
    tape_m = None
    if d['tape']:
        x, y, w, h, ang = d['tape']
        cx, cy = x + w / 2, y + h / 2
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
        tape_m = _poly(pts) & alpha0
    alpha = alpha0 & ~hole
    if tape_m is not None:
        alpha |= tape_m
    # torn edges: a rim of pale, lifted fibre, a few hairs reaching into the gap, then a toned band
    torn = hole & ~d['flap']
    if d['crease'].any():
        torn &= ~P.dilate(d['crease'], 1)
    rim = P.dilate(torn, 1, diag=False) & alpha & ~(d['flap']) & (P.vnoise(W, H, 1.3, rng, 1) > -0.45)
    a[~alpha] = 0
    _tone_and_fox(a, side, rng, alpha)
    P.put(a, rim, P.C('paper', 7))
    hairs = P.dilate(rim, 1, diag=False) & torn & (P.vnoise(W, H, 0.8, rng, 1) > 0.55)
    if d['mend'] is not None:
        hairs &= ~P.dilate(d['mend'], 2)
    P.put(a, hairs, P.C('paper', 7))
    a[hairs, 3] = 255
    alpha |= hairs
    band = P.dilate(torn, 3) & ~P.dilate(torn, 1) & alpha
    P.shift_ramp(a, band & (P.vnoise(W, H, 2.2, rng, 1) > -0.3), -1)
    # dog-ear: the flap shows the back of the leaf, its old outer edges toned; the fold catches the lamp
    if d['flap'].any():
        f = d['flap'] & alpha0
        v = 0.45 + 0.12 * P.vnoise(W, H, 5, rng, 1) - 0.25 * (P.erode(f, 2) == 0)
        rgb, _ = P.quant(np.clip(v, 0, 0.999), 'paper', 2, 5)
        P.put(a, f, rgb)
        fe = f & ~P.erode(f, 1)
        P.shift_ramp(a, fe & ~P.dilate(d['crease'], 1), -2)
        P.put(a, d['crease'] & alpha0, P.C('paper', 8))
        # its shadow on the page, away from the lamp
        sh = P.shift(f, 1, 1) & ~f & alpha & ~d['crease']
        P.shift_ramp(a, sh, -2)
        P.shift_ramp(a, P.shift(f, 2, 2) & ~f & ~sh & alpha & ~d['crease'], -1)
        a[f, 3] = 255
        alpha |= f
    # the mends
    if tape_m is not None:
        base_t = np.array((218, 194, 140))
        nz = P.vnoise(W, H, 2.0, rng, 1)
        tcol = np.where((nz > 0.35)[..., None], base_t - 12, base_t).astype(np.uint8)
        a[tape_m, :3] = tcol[tape_m]
        a[tape_m, 3] = 255
        # the tear shows through the tape as a dark seam
        seam = tape_m & d['mend']
        a[seam, :3] = (150, 116, 78)
        e = tape_m & ~P.erode(tape_m, 1)
        a[e, :3] = (176, 138, 84)
        sh = P.shift(tape_m, 1, 1) & ~tape_m & alpha
        P.shift_ramp(a, sh, -1)
    for (x, y) in d['stitches']:
        # a stitch across the tear: thread over, needle holes either side
        x0, y0, x1, y1 = int(round(x - 3)), int(round(y + 1.4)), int(round(x + 3)), int(round(y - 1.4))
        for t in np.linspace(0, 1, 9):
            xx, yy = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            if 0 <= xx < W and 0 <= yy < H:
                a[yy, xx] = (132, 112, 96, 255) if t < 0.5 else (112, 92, 80, 255)
                alpha[yy, xx] = True
                if yy + 1 < H and a[yy + 1, xx, 3] and (yy + 1, xx) != (yy, xx):
                    pass
        for (hx, hy) in ((x0 - 1, y0), (x1 + 1, y1)):
            if 0 <= hx < W and 0 <= hy < H:
                a[hy, hx] = (70, 50, 44, 255)
        xx, yy = int(round((x0 + x1) / 2)), int(round((y0 + y1) / 2)) - 1
        if 0 <= xx < W and 0 <= yy < H and a[yy, xx, 3]:
            a[yy, xx, :3] = (184, 166, 146)
    a[~alpha] = 0
    # the leaf beneath, seen through the holes: intact, in the top leaf's shade
    ub = under_base if under_base is not None else base
    u = ub.copy()
    P.shift_ramp(u, u[..., 3] > 0, -3)
    holes_now = alpha0 & ~alpha
    sh1 = holes_now & (P.shift(alpha, 1, 1) | P.shift(alpha, 0, 1) | P.shift(alpha, 1, 0))
    sh2 = holes_now & (P.shift(alpha, 2, 2) | P.shift(alpha, 2, 1) | P.shift(alpha, 1, 2)) & ~sh1
    sh3 = holes_now & (P.shift(alpha, 3, 3) | P.shift(alpha, 3, 2)) & ~sh1 & ~sh2
    P.shift_ramp(u, sh1, -3)
    P.shift_ramp(u, sh2, -2)
    P.shift_ramp(u, sh3 & (P.vnoise(W, H, 1.2, rng, 1) > -0.2), -1)
    # a darker line where the torn edge stands just above the leaf beneath
    P.put(u, holes_now & P.shift(alpha, 1, 1) & P.shift(alpha, 0, 1), P.C('fox', 0))
    # rects of the holes (paper coords), for the renderer to lay the leaf beneath under them
    rects = [r for r in _components(P.dilate(holes_now, 1) & alpha0) if (r[2] - r[0]) * (r[3] - r[1]) >= 3]
    return a, u, rects


def _tone_bands(a, side, rng, alpha, wave):
    """Age, in clean bands that follow the sheet's own (worn) edge: brown deepest at the fore-edge and
    the foot, paler at the head, a tan line down the gutter. Kept out of the text block: the fore-edge
    bands stop 18 px in, the foot's 9 px in."""
    X, Y = P.grid(W, H)
    xo = X if side == 'R' else (W - 1 - X)                 # 0 at the gutter, W-1 at the fore-edge
    sheet = alpha | wave
    d = _depth(alpha, 20)
    dist_fore = (W - 1 - xo)
    n_y = _smooth1d(H, rng, ((70, 1.0), (28, 0.4)))
    n_x = _smooth1d(W, rng, ((70, 1.0), (28, 0.4)))
    fore_zone = dist_fore < 18
    foot_zone = Y > H - 10
    head_zone = Y < 7
    nb = n_y[Y.astype(int)]
    nf = n_x[X.astype(int)]
    zone = fore_zone | foot_zone | head_zone
    t1 = np.where(fore_zone, 14.5 + 2.5 * nb, np.where(foot_zone, 8.2 + 0.8 * nf, 4.0 + 1.2 * nf))
    t2 = np.where(fore_zone, 7.5 + 2.2 * nb, np.where(foot_zone, 4.8 + 1.0 * nf, 2.0 + 0.8 * nf))
    t3 = np.where(fore_zone, 2.6 + 1.2 * nb, np.where(foot_zone, 2.0 + 0.6 * nf, 0.8))
    b1 = (d < t1) & zone & alpha
    b2 = (d < t2) & zone & alpha
    b3 = (d < t3) & (fore_zone | foot_zone) & alpha
    gut = (xo < 4.5 + 1.5 * nb) & alpha
    P.shift_ramp(a, b1 | gut, -1)
    P.shift_ramp(a, b2, -1)
    P.shift_ramp(a, b3, -1)
    for m, k in ((b1 & ~b2, (5, -7)), (b2, (8, -12))):
        a[m, 0] = np.clip(a[m, 0].astype(int) + k[0], 0, 255)
        a[m, 2] = np.clip(a[m, 2].astype(int) + k[1], 0, 255)
    # a few foxing spots, in the outer margin and by the gutter only
    for _ in range(rng.randint(5, 8)):
        for _try in range(30):
            if rng.random() < 0.7:
                x = rng.uniform(W - 17, W - 6)
            else:
                x = rng.uniform(3, 12)
            y = rng.uniform(14, H - 14)
            if side == 'L':
                x = W - 1 - x
            if alpha[int(y), int(x)] and d[int(y), int(x)] > 2.5:
                break
        r = rng.choice((0.6, 0.8, 1.0, 1.3))
        core = (np.hypot(X - x, Y - y) < r)
        halo = (np.hypot(X - x, Y - y) < r + 1.5) & ~core & ((X.astype(int) + Y.astype(int)) % 2 == 0)
        P.shift_ramp(a, halo & alpha, -1)
        P.put(a, core & alpha, P.C('fox', rng.choice((1, 2, 2, 3))))
    return b1 | gut


def worn_leaf(base, side, spec, under_base=None):
    """base: a clean page sheet (RGBA) for `side`; spec: the leaf's damage (see leaf_wear). Returns
    (page, under, holes, masks): masks is everything the wear touched (for the overlap check)."""
    rng = random.Random(7700 + spec['seed'] * 13 + (0 if side == 'R' else 1))
    d = leaf_wear(spec)
    if side == 'L':
        d = _mirror(d)
    a = base.copy()
    alpha0 = a[..., 3] > 0
    hole = (d['hole'] | d['wave']) & alpha0
    tape_m = None
    if d['tape']:
        x, y, w, h, ang = d['tape']
        cx, cy = x + w / 2, y + h / 2
        c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(cx + u * c - v * s_, cy + u * s_ + v * c) for u, v in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
        tape_m = _poly(pts) & alpha0
    alpha = alpha0 & ~hole
    if tape_m is not None:
        alpha |= tape_m
    a[~alpha] = 0
    tone = _tone_bands(a, side, rng, alpha, d['wave'])
    # torn edges (not the worn ones): a broad rim of pale split fibre, hairs reaching into the gap, and a
    # toned band behind
    torn = d['hole'] & ~d['flap'] & alpha0
    if d['crease'].any():
        torn &= ~P.dilate(d['crease'], 1)
    nz = P.vnoise(W, H, 1.3, rng, 1)
    rim = P.dilate(torn, 1, diag=False) & alpha & (nz > -0.5)
    rim2 = P.dilate(torn, 2) & alpha & ~rim & (nz > 0.15)
    P.put(a, rim2, P.C('paper', 6))
    P.put(a, rim, P.C('paper', 7))
    hairs = P.dilate(rim, 1, diag=False) & torn & (P.vnoise(W, H, 0.8, rng, 1) > 0.5)
    if d['mend'] is not None:
        hairs &= ~P.dilate(d['mend'], 2)
    P.put(a, hairs, P.C('paper', 7))
    a[hairs, 3] = 255
    alpha |= hairs
    band = P.dilate(torn, 4) & ~P.dilate(torn, 2) & alpha
    P.shift_ramp(a, band & (P.vnoise(W, H, 2.6, rng, 1) > -0.4), -1)
    # the worn edge: a hairline of lighter rubbed fibre here and there
    worn = P.dilate(d['wave'] & alpha0, 1, diag=False) & alpha & ~P.dilate(torn, 2)
    P.put(a, worn & (P.vnoise(W, H, 3.0, rng, 1) > 0.25), P.C('paper', 6))
    # the folded or curled-up bits show the back of the leaf, shaded; the fold catches the lamp
    for f, cr in ((d['flap'] & alpha0, d['crease']), (d['curl'], d['bend'])):
        if not f.any():
            continue
        v = 0.45 + 0.12 * P.vnoise(W, H, 5, rng, 1) - 0.25 * (P.erode(f, 2) == 0)
        rgb, _ = P.quant(np.clip(v, 0, 0.999), 'paper', 2, 5)
        P.put(a, f, rgb)
        fe = f & ~P.erode(f, 1)
        P.shift_ramp(a, fe & ~P.dilate(cr, 1), -2)
        P.put(a, cr, P.C('paper', 8))
        a[cr, 3] = 255
        sh = P.shift(f | cr, 1, 1) & ~f & ~cr & alpha
        P.shift_ramp(a, sh, -2)
        P.shift_ramp(a, P.shift(f | cr, 2, 2) & ~f & ~cr & ~sh & alpha, -1)
        a[f, 3] = 255
        alpha |= f | cr
    # creases: a dark line with its lit lip beside it, toward the lamp
    fold_m = np.zeros((H, W), bool)
    for dk, _lt in d['folds']:
        dk = dk & alpha
        lt = P.shift(dk, -1, -1) & ~dk & alpha
        P.shift_ramp(a, dk, -2)
        P.put(a, lt, P.C('paper', 7))
        fold_m |= dk | lt
    if tape_m is not None:
        base_t = np.array((218, 194, 140))
        nz2 = P.vnoise(W, H, 2.0, rng, 1)
        tcol = np.where((nz2 > 0.35)[..., None], base_t - 12, base_t).astype(np.uint8)
        a[tape_m, :3] = tcol[tape_m]
        a[tape_m, 3] = 255
        seam = tape_m & d['mend']
        a[seam, :3] = (150, 116, 78)
        e = tape_m & ~P.erode(tape_m, 1)
        a[e, :3] = (176, 138, 84)
        P.shift_ramp(a, P.shift(tape_m, 1, 1) & ~tape_m & alpha, -1)
    for (x, y) in d['stitches']:
        x0, y0, x1, y1 = int(round(x - 3)), int(round(y + 1.4)), int(round(x + 3)), int(round(y - 1.4))
        for t in np.linspace(0, 1, 9):
            xx, yy = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            if 0 <= xx < W and 0 <= yy < H:
                a[yy, xx] = (132, 112, 96, 255) if t < 0.5 else (112, 92, 80, 255)
                alpha[yy, xx] = True
        for (hx, hy) in ((x0 - 1, y0), (x1 + 1, y1)):
            if 0 <= hx < W and 0 <= hy < H:
                a[hy, hx] = (70, 50, 44, 255)
    a[~alpha] = 0
    # the leaf beneath, seen through the holes and past the worn edge: darker, its own edge worn a
    # little differently (so the silhouette stays broken), the top leaf's shadow on it
    ub = under_base if under_base is not None else base
    u = ub.copy()
    uw = _wave(random.Random(rng.random()), [spec['tab']] if spec.get('tab') else [])
    uw = P.erode(uw, 1) if uw.any() else uw
    if side == 'L':
        uw = uw[:, ::-1]
    u[uw] = 0
    big = spec.get('big')
    r2 = random.Random(spec['seed'] * 7 + 3)
    um = None
    if big and big[0] == 'corner':
        um = _rip_corner(r2, big[1] * 0.5, big[2] * 0.45)
    elif big and big[0] == 'chunk':
        c0, c1 = big[1], big[2]
        um = _chunk(r2, c0 + (c1 - c0) * 0.3, c1 - (c1 - c0) * 0.15, big[3] * 0.45)
    if um is not None:
        u[(um[:, ::-1] if side == 'L' else um)] = 0
    P.shift_ramp(u, u[..., 3] > 0, -4)
    holes_now = alpha0 & ~alpha
    sh1 = holes_now & (P.shift(alpha, 1, 1) | P.shift(alpha, 0, 1) | P.shift(alpha, 1, 0))
    sh2 = holes_now & (P.shift(alpha, 2, 2) | P.shift(alpha, 2, 1) | P.shift(alpha, 1, 2)) & ~sh1
    sh3 = holes_now & (P.shift(alpha, 3, 3) | P.shift(alpha, 3, 2)) & ~sh1 & ~sh2
    # deep in a torn hole the leaf beneath lies in the top leaf's shadow: a step darker
    P.shift_ramp(u, holes_now & d['hole'] & (u[..., 3] > 0), -1)
    P.shift_ramp(u, sh1 & (u[..., 3] > 0), -3)
    P.shift_ramp(u, sh2 & (u[..., 3] > 0), -2)
    P.shift_ramp(u, sh3 & (u[..., 3] > 0) & (P.vnoise(W, H, 1.2, rng, 1) > -0.2), -1)
    P.put(u, holes_now & P.shift(alpha, 1, 1) & P.shift(alpha, 0, 1) & (u[..., 3] > 0), P.C('fox', 0))
    # the renderer lays the leaf beneath only under these rects: the big holes, and thin bands along the
    # worn fore-edge, foot and head
    inner = holes_now & ~(d['wave'] & ~P.dilate(d['hole'], 2))
    rects = [r for r in _components(P.dilate(inner, 1) & alpha0) if (r[2] - r[0]) * (r[3] - r[1]) >= 3]
    xf0, xf1 = (W - 7, W) if side == 'R' else (0, 7)
    rects += [[xf0, 0, xf1, H], [0, H - 6, W, H], [0, 0, W, 3]]
    masks = hole | d['flap'] | d['curl'] | d['bend'] | fold_m
    if tape_m is not None:
        masks |= tape_m
    return a, u, rects, dict(damage=masks & alpha0, tone=tone)


# ===================================================================================== the boards
BOARD_GREY = [(92, 84, 80), (118, 108, 100), (146, 134, 122), (170, 158, 142)]


def worn_board_shape(W, H, rng):
    """The board's outline after a century of being dropped on its corners: the two outer corners
    crushed round (one more than the other), the hinge corners softened, a few small knocks in the edges."""
    X, Y = P.grid(W, H)
    m = np.ones((H, W), bool)
    nz = P.vnoise(W, H, 1.5, rng, 1)
    for (cx, cy, r) in ((W - 1 - 9, 9, 9.0), (W - 1 - 6, H - 1 - 6, 6.0), (4, 4, 4.0), (4, H - 1 - 4, 4.5)):
        q = ((X > cx) if cx > W / 2 else (X < cx)) & ((Y < cy) if cy < H / 2 else (Y > cy))
        m &= ~(q & (np.hypot(X - cx, Y - cy) > r + 0.7 * nz))
    # knocks: shallow bites out of the edges
    for (x, y) in ((rng.uniform(60, 200), 0), (rng.uniform(40, 230), H - 1), (W - 1, rng.uniform(90, 220))):
        r = rng.uniform(1.4, 2.2)
        m &= ~(np.hypot(X - x, Y - y) < r)
    return m


def _grey_board(a, zone, rng):
    """Where the leather has worn through: the grey pasteboard, its fibres a little furred."""
    H, W = zone.shape
    v = 0.5 + 0.25 * P.vnoise(W, H, 1.6, rng, 1)
    idx = np.clip((v * len(BOARD_GREY)).astype(int), 0, len(BOARD_GREY) - 1)
    cols = np.array(BOARD_GREY, np.uint8)[idx]
    a[zone, :3] = cols[zone]
    a[zone, 3] = 255
    # the pasteboard's laminations show as fine darker lines round the worn edge
    lam = zone & (np.abs(P.vnoise(W, H, 3.0, rng, 1)) < 0.08)
    a[lam, :3] = BOARD_GREY[0]


def board_wear(a, m, rng, lost_corner=True):
    """Leather worn through at the corners (grey board showing, the leather's torn lip lifted round it),
    cracked and peeling along the hinge and the edges."""
    H, W = m.shape
    X, Y = P.grid(W, H)
    nz = P.vnoise(W, H, 2.0, rng, 1)
    d = _depth(m, 12)
    zone = np.zeros((H, W), bool)
    corners = [(0, 0, 9), (0, H - 1, 10)] + ([(W - 1, 0, 11)] if lost_corner else [])
    for (cx, cy, r) in corners:
        zone |= m & (np.hypot(X - cx, Y - cy) < r + 3 * nz)
    # peeled patches along the edges, where the leather lifted and broke away
    for (x, y, r) in ((rng.uniform(70, 110), 1, 4.5), (rng.uniform(150, 190), H - 2, 5.5), (1, rng.uniform(120, 160), 4.0),
                      (1, rng.uniform(220, 260), 3.2), (rng.uniform(210, 240), 1, 3.0)):
        zone |= m & (np.hypot((X - x) * 1.0, (Y - y) * 1.5) < r + 1.8 * nz) & (d < 6)
    zone &= m
    _grey_board(a, zone, rng)
    lip = P.dilate(zone, 1) & m & ~zone
    P.put(a, lip & P.shift(zone, -1, -1), P.C('suede', 3))
    P.put(a, lip & ~P.shift(zone, -1, -1), P.C('suede', 1))
    P.shift_ramp(a, zone & (P.shift(~zone, 1, 1) & m), -1)
    # the hinge: the leather cracked along the joint, flakes of it lifting
    crack = np.zeros((H, W), bool)
    x = 4.0
    for y in range(2, H - 2):
        x += rng.gauss(0, 0.35)
        x = min(6.0, max(3.0, x))
        if rng.random() < (0.9 if (y < 90 or y > H - 90) else 0.35):
            crack[y, int(round(x))] = True
    crack &= m & ~zone
    P.put(a, crack, P.C('leath', 0))
    P.put(a, P.shift(crack, 1, 0) & m & ~crack & ~zone, P.C('suede', 2))
    for _ in range(9):
        y0 = rng.choice((rng.uniform(8, 80), rng.uniform(H - 80, H - 8), rng.uniform(80, H - 80)))
        fl = m & (np.hypot((X - 6.5) * 1.4, Y - y0) < rng.uniform(1.6, 2.8)) & (X > 4)
        P.put(a, fl, P.C('suede', 2))
        P.put(a, fl & ~P.shift(fl, 1, 1), P.C('suede', 4))
        P.put(a, P.shift(fl, 1, 1) & ~fl & m, P.C('leath', 0))
    # craquelure in from the head and tail edges
    for _ in range(26):
        top = rng.random() < 0.5
        x0 = rng.uniform(14, W - 16)
        y0 = 1 if top else H - 2
        ln = rng.randint(2, 5)
        dx = rng.uniform(-0.6, 0.6)
        for t in range(ln):
            xx, yy = int(round(x0 + dx * t)), y0 + (t if top else -t)
            if 0 <= xx < W and 0 <= yy < H and m[yy, xx] and not zone[yy, xx]:
                a[yy, xx, :3] = P.C('leath', 0)
                if xx + 1 < W and m[yy, xx + 1]:
                    a[yy, xx + 1, :3] = P.C('suede', 1)
    return zone


def lost_brass(a, bm, nails, rng):
    """Where a brass corner piece has come away: its shape kept in darker, unfaded leather with the
    pressed line of its edge, three empty nail holes, a green stain round them."""
    H, W = bm.shape
    inner = P.erode(bm, 1)
    P.put(a, bm, P.C('leath', 3))
    P.put(a, bm & (P.vnoise(W, H, 2.2, rng, 1) > 0.3), P.C('leath', 4))
    P.put(a, bm & ~inner, P.C('leath', 1))
    P.put(a, P.shift(bm, 1, 1) & ~bm, P.C('leath', 5))
    holes = nails & ~P.erode(nails, 1)
    for ys, xs in [np.nonzero(nails)]:
        pass
    P.put(a, P.dilate(nails, 1) & ~nails & bm, P.C('verd', 0))
    P.put(a, nails, (24, 14, 16))
    P.put(a, P.shift(nails, 1, 1) & ~nails, P.C('suede', 2))


def dent_brass(a, bm, rng, corner='br'):
    """A corner piece knocked: a dent with its lit lip, the tip bent up off the board, tarnish dark."""
    H, W = bm.shape
    ys, xs = np.nonzero(bm)
    if not len(xs):
        return
    X, Y = P.grid(W, H)
    cx, cy = W - 13, H - 9
    dent = bm & (np.hypot(X - cx, (Y - cy) * 1.2) < 3.0)
    P.put(a, dent, P.C('brass', 2))
    P.put(a, dent & (np.hypot(X - cx - 1.2, Y - cy - 1.0) > 2.2) & (X + Y > cx + cy), P.C('brass', 6))
    P.put(a, dent & (np.hypot(X - cx + 0.8, Y - cy + 0.8) < 1.0), P.C('brass', 1))
    # tarnish: patches gone dull brown, verdigris in the crevices
    tn = P.vnoise(W, H, 2.5, rng, 2)
    P.shift_ramp(a, bm & (tn > 0.2) & ~dent, -1)
    P.put(a, bm & (tn < -0.7) & (P.vnoise(W, H, 1.2, rng, 1) > 0.45) & ~P.erode(bm, 2), P.C('verd', 0))
    # the tip lifted: a lit edge and a gap of shadow under it
    tip = bm & (X + Y > (W - 1) + (H - 1) - 7)
    P.put(a, tip & ~P.shift(tip, -1, -1), P.C('brass', 7))


def spine_split(sp, rng, head_rows=16, cx=4.5):
    """The spine's leather split at its head, the sewing threads come loose out of it."""
    H, W = sp.shape[:2]
    m = sp[..., 3] > 0
    gap = np.zeros((H, W), bool)
    x = cx
    for y in range(0, head_rows):
        x += rng.gauss(0, 0.3)
        w = 1.6 * (1 - y / head_rows) + 0.4
        for xx in range(int(round(x - w / 2)), int(round(x + w / 2)) + 1):
            if 0 <= xx < W:
                gap[y, xx] = True
    gap &= m
    P.put(sp, gap, (20, 10, 12))
    P.put(sp, P.shift(gap, -1, 0) & m & ~gap, P.C('suede', 3))
    P.put(sp, P.shift(gap, 1, 0) & m & ~gap, P.C('leath', 1))
    # loose threads lying out over the leather
    for (pts, col) in ((((cx, 9), (cx + 1.5, 5), (cx + 3.5, 1)), (214, 200, 168)), (((cx - 0.4, 12), (cx - 2.0, 7), (cx - 3.4, 2)), (186, 168, 136)),
                       (((cx + 0.2, 6), (cx + 1.0, 3), (cx + 0.4, 0)), (226, 214, 184))):
        for t in np.linspace(0, 1, 14):
            p0, p1, p2 = [np.array(q) for q in pts]
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
            xx, yy = int(round(q[0])), int(round(q[1]))
            if 0 <= xx < W and 0 <= yy < H:
                sp[yy, xx] = (*col, 255)
