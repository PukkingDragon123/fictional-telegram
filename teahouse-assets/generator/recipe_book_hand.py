"""Drawn by hand: the pen-and-wash language of the tea master's ledger, at pixel scale.

    inkwash(raw, k, seed)     a lit pixel painting redrawn as a naturalist's study: a confident pen contour
                              (heavy on the side turned from the lamp, thin and broken where it is lit),
                              the inner lines and details in a finer pen, form modelled with hand-placed
                              hatching and cross-hatching (every hatch its own stroke: it starts and stops
                              where the hand did, jogs, thins at its ends), then transparent watercolour
                              washes laid over the ink: the paper shows through them, they pool darker at
                              their wet edges, run a pixel past the line here, stop short of it there, and
                              miss a spot or two. Washes are translucent pixels (alpha < 255) so the real
                              page shows through; ink is opaque.
    pen(a, pts, rng, ...)     one pen stroke: lands with weight, thins, lifts off (tapered), slight wobble
    ruled_box(a, ...)         four strokes ruled by hand: uneven, tapering, overshooting at the corners
    deckle(w, h, rng)         a torn / deckled paper edge mask
    rotate(a, deg)            a small rotation by three integer shears (no resampling: pixels survive)
    cluster_tone(v, cols)     tone quantised with hand-placed clusters, never a smooth ramp or a dither
"""
import math
import random

import numpy as np

import recipe_book_paint as P
import pixel

PAPER = np.array((241, 229, 197), float)        # the page the washes are judged against
INK_K = np.array((30, 21, 26), float)           # iron-gall ink, where the pen pressed
INK_H = np.array((62, 44, 42), float)           # the hatching pen, finer and a touch warmer
INK_L = np.array((104, 80, 66), float)          # the dry, lifting pen on the lit side
LAMP = (-1.0, -1.0)                             # light from the upper left


# ------------------------------------------------------------------------------------------ small tools
def _sh(m, dx, dy):
    return P.shift(m, dx, dy)


def _nb4(m):
    return _sh(m, 1, 0) | _sh(m, -1, 0) | _sh(m, 0, 1) | _sh(m, 0, -1)


def _nb8(m):
    o = _nb4(m)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        o |= _sh(m, dx, dy)
    return o


def _blur(f, r=1, n=1):
    for _ in range(n):
        H, W = f.shape
        p = np.pad(f, r, mode='edge')
        g = np.zeros_like(f)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                g += p[r + dy:r + dy + H, r + dx:r + dx + W]
        f = g / (2 * r + 1) ** 2
    return f


def _mmean(v, m, r=1, n=1):
    """Mean of v over a (2r+1)^2 window, counting only pixels in m."""
    num = _blur(np.where(m, v, 0.0), r, n)
    den = _blur(m.astype(float), r, n)
    return np.where(den > 1e-6, num / np.maximum(den, 1e-6), v)


def label(m, conn8=False):
    """Connected components: (labels, count)."""
    H, W = m.shape
    lab = np.zeros((H, W), np.int32)
    n = 0
    nbs = ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if conn8 else ())
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        st = [(y0, x0)]
        lab[y0, x0] = n
        while st:
            y, x = st.pop()
            for dy, dx in nbs:
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    st.append((yy, xx))
    return lab, n


def noise(W, H, cell, seed, octv=1):
    return P.vnoise(W, H, max(1.2, cell), random.Random(seed), octv)


def _ramp_map(rgb, m):
    """Each painted pixel -> (ramp id, position 0..1 along its ramp, ramp name list)."""
    names = list(pixel.RAMPS)
    rid_of = {r: i for i, r in enumerate(names)}
    allc, alli, allr = [], [], []
    for r in names:
        cs = pixel.RAMPS[r]
        for j, c in enumerate(cs):
            allc.append(c); alli.append(j / max(1, len(cs) - 1)); allr.append(rid_of[r])
    allc = np.array(allc, float)
    H, W = m.shape
    rid = np.full((H, W), -1, np.int32)
    pos = np.zeros((H, W))
    flat = rgb[m]
    uniq, inv = np.unique(flat, axis=0, return_inverse=True)
    rr = np.zeros(len(uniq), np.int32); pp = np.zeros(len(uniq))
    for k, c in enumerate(uniq):
        hit = pixel.LOOKUP.get(tuple(int(v) for v in c))
        if hit:
            r, i = hit
            rr[k] = rid_of[r]; pp[k] = i / max(1, len(pixel.RAMPS[r]) - 1)
        else:
            j = int(((allc - c) ** 2).sum(1).argmin())
            rr[k] = allr[j]; pp[k] = alli[j]
    rid[m] = rr[inv.ravel()]
    pos[m] = pp[inv.ravel()]
    return rid, pos, names


def _parts(rid, m, min_px):
    """Regions painted from one ramp and touching: the parts of the drawing. Specks smaller than min_px
    join the neighbour they touch most."""
    H, W = m.shape
    lab = np.zeros((H, W), np.int32)
    n = 0
    for r in np.unique(rid[m]):
        l, k = label(m & (rid == r))
        lab[l > 0] = l[l > 0] + n
        n += k
    for _ in range(4):
        sizes = np.bincount(lab.ravel(), minlength=n + 1)
        small = [i for i in range(1, n + 1) if 0 < sizes[i] < min_px]
        if not small:
            break
        for i in small:
            cm = lab == i
            ring = _nb4(cm) & m & ~cm
            if not ring.any():
                continue
            vals, cnt = np.unique(lab[ring], return_counts=True)
            lab[cm] = vals[cnt.argmax()]
    return lab


def _split(lab, m, r=2, min_core=12):
    """Split parts at their thin necks (a leaf from the stem it grows on): the cores that survive an
    erosion of r px become separate forms, grown back over their own pixels; what's left (stems,
    stalks) is its own part."""
    H, W = m.shape
    out = np.zeros((H, W), np.int32)
    n = 0
    for i in np.unique(lab[m]):
        pm = lab == i
        cores, k = label(P.erode(pm, r))
        sizes = np.bincount(cores.ravel(), minlength=k + 1)
        good = [j for j in range(1, k + 1) if sizes[j] >= min_core]
        if len(good) <= 1:
            n += 1
            out[pm] = n
            continue
        seed = np.zeros((H, W), np.int32)
        for j in good:
            n += 1
            seed[cores == j] = n
        for _ in range(r + 1):
            grow = seed.copy()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sh = P.shift(seed, dx, dy)
                take = pm & (grow == 0) & (sh > 0)
                grow[take] = sh[take]
            seed = grow
        rest = pm & (seed == 0)
        if rest.any():
            rl, rk = label(rest)
            for j in range(1, rk + 1):
                n += 1
                seed[rl == j] = n
        out[pm] = seed[pm]
    return out


def _hatch_lines(mask, d, spacing, rng, phase=None, jog=0.3, gap=0.25, trim=True):
    """Hand-placed hatching inside mask: parallel diagonal strokes, d = +1 ('/', x + y = c) or -1
    ('\\', x - y = c). Each stroke is drawn on its own: it starts and stops a pixel early or late, now
    and then jogs over by a pixel or skips one where the pen hopped, and the spacing breathes.
    Returns (body, ends) masks: ends are the thinner first/last pixels of each stroke."""
    H, W = mask.shape
    body = np.zeros((H, W), bool)
    ends = np.zeros((H, W), bool)
    if not mask.any():
        return body, ends
    ys, xs = np.nonzero(mask)
    key = xs + ys if d > 0 else xs - ys
    c0, c1 = key.min(), key.max()
    c = c0 + (rng.randrange(spacing) if phase is None else phase % spacing)
    while c <= c1:
        if d > 0:
            xr = np.arange(max(0, c - H + 1), min(W, c + 1))
            yr = c - xr
        else:
            xr = np.arange(max(0, c), min(W, H + c))
            yr = xr - c
        ok = (yr >= 0) & (yr < H)
        xr, yr = xr[ok], yr[ok]
        inm = mask[yr, xr]
        # runs of consecutive in-mask pixels along this stroke
        i = 0
        n = len(xr)
        while i < n:
            if not inm[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and inm[j + 1]:
                j += 1
            run = list(range(i, j + 1))
            if trim and len(run) > 3:
                run = run[rng.choice((0, 0, 1)):]
                run = run[:len(run) - rng.choice((0, 1, 1))]
            if len(run) >= 2:
                pts = [(yr[q], xr[q]) for q in run]
                if len(pts) >= 6 and rng.random() < jog:
                    # the hand drifts: the rest of the stroke steps over by one pixel
                    at = rng.randrange(2, len(pts) - 2)
                    s = rng.choice((-1, 1))
                    moved = [(y + s, x) for (y, x) in pts[at:]]
                    if all(0 <= y < H and mask[y, x] for y, x in moved):
                        pts = pts[:at] + moved
                if len(pts) >= 7 and rng.random() < gap:
                    at = rng.randrange(2, len(pts) - 3)
                    pts = pts[:at] + pts[at + 1:]
                for q, (y, x) in enumerate(pts):
                    if q == 0 or q == len(pts) - 1:
                        ends[y, x] = True
                    else:
                        body[y, x] = True
            i = j + 1
        c += spacing + (1 if rng.random() < 0.22 else 0) - (1 if spacing > 3 and rng.random() < 0.15 else 0)
    return body, ends & ~body


def _freehand(mask, val, thr, angle, spacing, rng, jitter=0.07, bend=0.7, ang_j=3.0, gap=0.2):
    """Freehand hatching: a family of roughly parallel pen strokes at `angle` (degrees, screen y down),
    `spacing` px apart. Every stroke is drawn on its own: its angle wanders a few degrees, it bows a
    little, it runs from the dark side until the value passes its own threshold (thr +- jitter, so the
    shading edge is ragged, not ruled), and now and then the pen hops. Only pixels in mask are inked.
    Returns (body, ends): the stroke pixels and its thinner first/last pixels."""
    H, W = mask.shape
    body = np.zeros((H, W), bool)
    ends = np.zeros((H, W), bool)
    region = mask & (val < thr + jitter)
    if not region.any():
        return body, ends
    ys, xs = np.nonzero(region)
    cx, cy = xs.mean() + 0.5, ys.mean() + 0.5
    th0 = math.radians(angle)
    px, py = -math.sin(th0), math.cos(th0)
    proj = (xs + 0.5 - cx) * px + (ys + 0.5 - cy) * py
    reach = np.hypot(xs + 0.5 - cx, ys + 0.5 - cy).max() + 2
    c = proj.min() + rng.uniform(0, spacing)
    while c <= proj.max() + 0.5:
        th = th0 + math.radians(rng.gauss(0, ang_j))
        ux, uy = math.cos(th), math.sin(th)
        bx, by = cx + px * c, cy + py * c
        b = rng.uniform(-bend, bend)
        tt = rng.uniform(-jitter, jitter)
        seq = []
        last = None
        for i in range(int(2 * reach / 0.5) + 1):
            s_ = -reach + i * 0.5
            f = s_ / reach
            ox = bx + ux * s_ + px * b * (1 - f * f)
            oy = by + uy * s_ + py * b * (1 - f * f)
            xi, yi = int(math.floor(ox)), int(math.floor(oy))
            if (xi, yi) == last:
                continue
            last = (xi, yi)
            seq.append((yi, xi))
        # drop elbows: a pixel whose neighbours already touch diagonally
        clean = []
        for q in seq:
            if len(clean) >= 2:
                y0, x0 = clean[-2]
                if abs(q[0] - y0) <= 1 and abs(q[1] - x0) <= 1:
                    clean[-1] = q
                    continue
            clean.append(q)
        inm = [0 <= y < H and 0 <= x < W and mask[y, x] and val[y, x] < thr + tt for (y, x) in clean]
        i = 0
        n = len(clean)
        while i < n:
            if not inm[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and inm[j + 1]:
                j += 1
            pts = clean[i:j + 1]
            if len(pts) > 3:
                pts = pts[rng.choice((0, 0, 1)):]
                pts = pts[:len(pts) - rng.choice((0, 0, 1))]
            if len(pts) >= 7 and rng.random() < gap:
                at = rng.randrange(2, len(pts) - 3)
                pts = pts[:at] + pts[at + 1:]
            if len(pts) >= 2:
                for k_, (y, x) in enumerate(pts):
                    (ends if k_ in (0, len(pts) - 1) else body)[y, x] = True
            i = j + 1
        c += spacing + (0.6 if rng.random() < 0.3 else 0) - (0.4 if rng.random() < 0.2 else 0)
    return body, ends & ~body


def _lift(c, lo):
    """A watercolour can't go as dark as ink: lift a pigment toward the paper until its value is lo."""
    lum = c[0] * 0.3 + c[1] * 0.55 + c[2] * 0.15
    if lum >= lo:
        return c
    pl = PAPER[0] * 0.3 + PAPER[1] * 0.55 + PAPER[2] * 0.15
    f = (lo - lum) / max(1e-6, pl - lum)
    return c * (1 - f) + PAPER * f


def _over(T, O, paper=PAPER):
    """Visible colour T judged over the paper, with opacity O -> the pigment to store with alpha O."""
    Ox = np.maximum(O, 1e-3)[..., None]
    pig = (T - paper * (1 - Ox)) / Ox
    return np.clip(pig, 0, 255)


# ------------------------------------------------------------------------------------------ the study
def inkwash(raw, k=1.0, seed=1, hatch=True, shadow=True, palette=48, paper=PAPER, parts=None,
            pure=False, quiet=(), lines=None, plain=None):
    """Redraw a lit pixel painting (raw: RGBA, opaque = the subject) as pen, hatching and wash.
    k is the drawing's scale (1 = the 150 px plate; ~0.55 a card; ~0.2 a thumbnail): it sets the pen
    weight, the hatch spacing and how much of the hand's looseness shows. Returns RGBA: opaque ink,
    translucent washes (the page shows through), alpha 0 for bare paper."""
    H, W = raw.shape[:2]
    m = raw[..., 3] == 255
    out = np.zeros((H, W, 4), np.uint8)
    if m.sum() < 4:
        return out
    rr = random.Random(seed)
    rs = np.random.default_rng(seed)
    big, mid, tiny = k >= 0.75, k >= 0.42, k < 0.3
    # one subject: crumbs and specks lying apart from it are clutter, not drawing
    cl, cn = label(m, conn8=True)
    if cn > 1:
        sz = np.bincount(cl[m], minlength=cn + 1)
        keep = sz >= max(6, 0.012 * sz.max())
        keep[0] = False
        m = m & keep[cl]
        raw = raw.copy(); raw[~m] = 0
    rgb = raw[..., :3].astype(float)
    rid, pos, names = _ramp_map(raw[..., :3], m)
    # the parts of the drawing: one per drawn form (a berry, a leaf) where the painter says which form a
    # pixel belongs to (parts), and within a form one per colour
    key = rid.astype(np.int64)
    if parts is not None:
        # pure: the forms alone (a white petal shaded from two ramps is still one petal)
        key = (parts.astype(np.int64) + 1) if pure else key * 65536 + parts.astype(np.int64)
    lab = _parts(key, m, max(3, int(14 * k * k)))
    if not tiny and not pure:
        lab = _split(lab, m, 2 if big else 1, 12 if big else 8)
    # the painted value, without its dither: the mean of its own part round it
    vs = _mmean(pos, m & (lab == lab), 1, 1) if tiny else pos.copy()
    if not tiny:
        same = np.zeros((H, W)); cnt = np.zeros((H, W))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ls = np.roll(np.roll(lab, dy, 0), dx, 1)
                ps = np.roll(np.roll(pos, dy, 0), dx, 1)
                w = (ls == lab) & m
                same += ps * w; cnt += w
        vs = np.where(m, same / np.maximum(cnt, 1), 0)
    vb = np.zeros((H, W))
    for i in np.unique(lab[m]):
        pm = lab == i
        vb[pm] = _mmean(vs, pm, 1, 2 if big else 1)[pm]

    # ---- the outline: which way each edge faces
    sm = _blur(m.astype(float), 1, 2)
    gy, gx = np.gradient(sm)
    gl = np.maximum(1e-6, np.hypot(gx, gy))
    nx, ny = -gx / gl, -gy / gl
    away = (nx * -LAMP[0] + ny * -LAMP[1]) / math.hypot(*LAMP)         # > 0: turned from the lamp
    edge = m & _nb4(~m)
    gapn = noise(W, H, 2.6 * max(k, 0.6), seed + 11)
    wob = noise(W, H, 3.5 * max(k, 0.6), seed + 12)
    ink = np.zeros((H, W, 3)); inkO = np.zeros((H, W), bool)

    def lay(mask, col):
        mask = mask & ~inkO
        col = np.asarray(col, float)
        ink[mask] = col[mask] if col.ndim == 3 else col
        inkO[mask] = True

    if tiny:
        lay(edge, INK_K * 0.85 + rgb * 0.15)
    else:
        lit = edge & (away < -0.4)
        broken = lit & (gapn > (0.3 if big else 0.55))
        heavy_in = m & ~edge & _nb4(edge & (away > (0.25 if big else 0.6) + 0.25 * wob))
        lay(edge & ~lit, INK_K)
        lay(lit & ~broken, INK_L * 0.6 + INK_K * 0.4)
        if big or k > 0.5:
            lay(heavy_in & ~_nb4(lit), INK_K * 0.88 + INK_H * 0.12)
    # ---- inner lines: where one part lies over another, and the painter's own dark details
    inner = np.zeros((H, W), bool)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        q = P.shift(lab, -dx, -dy) if True else None
        qm = P.shift(m, -dx, -dy)
        qv = P.shift(vs, -dx, -dy)
        diff = m & qm & (q != lab)
        inner |= diff & ((vs < qv - 0.02) | ((np.abs(vs - qv) <= 0.02) & ((dx > 0) | (dy > 0))))
    if not tiny:
        inner &= ~(gapn > (0.62 if big else 0.75))
        nbm = np.zeros((H, W)); nbc = np.zeros((H, W))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    ls = np.roll(np.roll(lab, dy, 0), dx, 1)
                    w = (ls == lab) & np.roll(np.roll(m, dy, 0), dx, 1)
                    nbm += np.roll(np.roll(pos, dy, 0), dx, 1) * w; nbc += w
        nbm = nbm / np.maximum(nbc, 1)
        det = m & ~edge & (nbc >= 5) & (pos < nbm - (0.16 if big else 0.22))
        vein = m & ~edge & (nbc >= 5) & (pos > nbm + (0.15 if big else 0.24)) & (vb < 0.85)
        det |= vein
        for qn in quiet:                                  # ramps whose painted grain is not drawn
            if qn in names:
                det &= rid != names.index(qn)
        if big:
            # a pen line, not a speck of the painting's grain: keep runs of 4 px or more
            dl, dn = label(det, conn8=True)
            if dn:
                dsz = np.bincount(dl.ravel(), minlength=dn + 1)
                keep = dsz >= 4
                keep[0] = False
                det = keep[dl]
        if plain is not None:                             # drawn by the given lines instead
            inner &= ~plain
            det &= ~plain
        if lines is not None:
            lay(lines & m & ~edge, INK_K * 0.82 + INK_H * 0.18)
        lay(inner, INK_K * 0.7 + INK_H * 0.3)
        lay(det & ~inner, INK_H * 0.85 + INK_L * 0.15)
    else:
        lay(inner, INK_K * 0.6 + rgb * 0.4)
    # ---- hatching: the form modelled by the pen before any colour goes on
    hb = np.zeros((H, W), bool); he = np.zeros((H, W), bool); hx = np.zeros((H, W), bool)
    HATCHED = np.zeros((H, W), bool)
    # small round forms (a berry, a bud): a few strokes in the shadow crescent, a spark of bare paper
    ROUND = {}
    for i in np.unique(lab[m]):
        pm = lab == i
        n_ = int(pm.sum())
        if n_ < 12 or n_ > 700 * k * k:
            continue
        ys, xs = np.nonzero(pm)
        ev = np.linalg.eigvalsh(np.cov(np.stack([xs, ys]))) if n_ > 3 else (1, 9)
        if ev[1] < 2.2 * max(ev[0], 1e-6):
            ROUND[int(i)] = True
    if hatch and not tiny:
        for i in np.unique(lab[m]):
            pm = lab == i
            if int(i) in ROUND:
                q = vb[pm]
                t = np.quantile(q, 0.28) + 0.005
                b1, e1 = _freehand(pm & ~edge, vb, t, -48 + rr.uniform(-10, 10), 2.4, rr, jitter=0.04, bend=0.3)
                hb |= b1; he |= e1
                HATCHED[pm & (vb < t)] = True
                continue
            core = P.erode(pm, 1) if big else pm
            if core.sum() < (24 if big else 14) or P.erode(pm, 2 if big else 1).sum() < 4:
                continue                                      # a stem or a needle: line and wash only
            ys, xs = np.nonzero(pm)
            ang = -48.0                                       # the right hand's natural hatch: '/'
            if len(xs) > 8:
                cv = np.cov(np.stack([xs, ys]))
                ev, evec = np.linalg.eigh(cv)
                if ev[1] > 2.4 * max(ev[0], 1e-6):
                    la = math.degrees(math.atan2(evec[1, 1], evec[0, 1]))
                    ang = la + 90                             # across the long axis of the form
                    while ang > 0:
                        ang -= 180
                    while ang <= -180:
                        ang += 180
                    if ang < -150:
                        ang += 180                            # keep it a forehand stroke
                    ang = max(-75.0, min(-20.0, ang)) if ang < 0 else ang
            ang += rr.uniform(-6, 6)
            q = vb[core]
            spread = np.quantile(q, 0.85) - np.quantile(q, 0.15)
            t1 = np.quantile(q, 0.38 if spread > 0.12 else 0.2) + 0.01
            t1 = min(t1, 0.56 if big else 0.46)
            t2 = min(t1 - 0.08, np.quantile(q, 0.12) + 0.01)
            b1, e1 = _freehand(core, vb, t1, ang, 3.0 if big else 3.2, rr)
            if big or k > 0.5:
                b2, e2 = _freehand(P.erode(core & (vb < t1), 1), vb, t2, ang + 90 + rr.uniform(-12, 12),
                                   4.2, rr, jitter=0.05, bend=0.5)
            else:
                b2, e2 = b1 & False, e1 & False
            hb |= b1 | b2; he |= e1 | e2
            hx |= (b1 | e1) & (b2 | e2)
            HATCHED[core & (vb < t1)] = True
        he &= ~hb
    lay(hx & ~inkO, INK_K * 0.6 + INK_H * 0.4)
    lay(hb, INK_H)
    lay(he, INK_H * 0.45 + INK_L * 0.55)

    # ---- washes over the drawing
    T = np.tile(paper, (H, W, 1)).astype(float)      # visible colour over paper
    O = np.zeros((H, W))                              # opacity of the colour
    big_n = noise(W, H, 18 * max(k, 0.5), seed + 21, 2)
    blo_n = noise(W, H, 7 * max(k, 0.5), seed + 23, 2)
    run_n = noise(W, H, 3 * max(k, 0.6), seed + 25)
    warm = np.array((196, 150, 76), float)
    SPARK = np.zeros((H, W), bool)
    for i in np.unique(lab[m]):
        pm = lab == i
        cols = np.array(pixel.RAMPS[names[int(np.bincount(rid[pm]).argmax())]], float)
        nr = len(cols)
        pp = pos[pm]
        base = cols[int(round(np.quantile(pp, 0.72) * (nr - 1)))]
        glaze = cols[int(round(max(0, np.quantile(pp, 0.22) * (nr - 1))))]
        base = _lift(base, 96)
        glaze = _lift(glaze, 58)
        # wet-in-wet: a second colour dropped into part of the wash (warmer), a hard boundary
        drift = pm & (big_n > 0.32) & (pm.sum() > 60)
        Tb = np.where(drift[..., None], base * 0.72 + warm * 0.28, base)
        aB = 0.72 if mid else 0.8
        T[pm] = (Tb * aB + paper * (1 - aB))[pm]
        O[pm] = aB
        # the light: thinner wash, the brightest left as bare paper with a dry-brush edge
        lt = pm & (vb > (0.8 if not tiny else 0.86))
        T[lt] = (base * 0.42 + paper * 0.58)
        O[lt] = 0.42
        if not tiny:
            hi = pm & (vb > 0.93) & (gapn > -0.3)
            if int(i) in ROUND:
                q = vb[pm]
                if q.max() - np.median(q) > 0.12:
                    hi |= pm & ~edge & (vb >= np.quantile(q, 0.92)) & (pos >= np.quantile(pos[pm], 0.85))
            T[hi] = paper; O[hi] = 0.0
            SPARK[hi] = True
        # the shadow glaze: a second, darker layer with its own hard wet edge
        gz = pm & (vb < (0.42 if not tiny else 0.34))
        gl_ = glaze * 0.86 + base * 0.14
        Tg = gl_ * 0.78 + T * 0.22
        T[gz] = Tg[gz]
        O[gz] = 1 - (1 - O[gz]) * 0.22
        hz = gz & HATCHED
        T[hz] = (T * 0.5 + (base * aB + paper * (1 - aB)) * 0.5)[hz]
        if not tiny:
            pool = gz & _nb4(pm & ~gz) & (rs.random((H, W)) < 0.85)
            T[pool] = T[pool] * 0.84
            O[pool] = np.minimum(0.97, O[pool] + 0.08)
            # pigment granulating in the deep wash
            gr = gz & (rs.random((H, W)) < 0.09)
            T[gr] = T[gr] * 0.9
        # the base wash's own wet edge, where it dried against the paper
        rim = pm & _nb4(~pm) & ~gz
        T[rim & (run_n > -0.2)] = (T * 0.88)[rim & (run_n > -0.2)]
        if big and pm.sum() > 400:
            # a back-run bloom: a paler patch where wet paint crept back into drying paint
            bl = pm & ~gz & (blo_n > 0.56) & (big_n < 0.1)
            T[bl] = T[bl] * 0.7 + paper * 0.3
            fr = pm & ~gz & _nb4(bl) & ~bl & (run_n > 0.2)
            T[fr] = T[fr] * 0.93
    if not tiny:
        # loose: on the lit side the wash stops short of the line, on the dark side it runs past it
        short = m & ~edge & _nb4(edge & (away < -0.35)) & (run_n > 0.05)
        T[short] = paper; O[short] = 0
        ring = _nb4(m) & ~m & (away > 0.25) & (run_n > 0.15)
        src = np.zeros((H, W, 3)); sc = np.zeros((H, W))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm_ = P.shift(m, dx, dy)
            src += np.stack([P.shift(T[..., c], dx, dy) for c in range(3)], -1) * sm_[..., None]; sc += sm_
        T[ring] = (src / np.maximum(sc, 1)[..., None])[ring] * 0.6 + paper * 0.4
        O[ring] = 0.4
        # a missed spot or two in the big washes
        nspots = (2 if big else 1)
        cand = np.argwhere(m & ~edge & (vb > 0.5) & (vb < 0.9) & ~inkO & P.erode(m, 3))
        for _ in range(nspots if len(cand) else 0):
            y, x = cand[rr.randrange(len(cand))]
            spot = np.zeros((H, W), bool)
            spot[y, x] = True
            for _g in range(rr.choice((3, 4, 5)) if big else 2):
                nb = _nb4(spot) & m & ~edge
                ys_, xs_ = np.nonzero(nb)
                if not len(ys_):
                    break
                j = rr.randrange(len(ys_))
                spot[ys_[j], xs_[j]] = True
                if rr.random() < 0.5 and len(ys_) > 1:
                    j = rr.randrange(len(ys_))
                    spot[ys_[j], xs_[j]] = True
            T[spot] = paper; O[spot] = 0

    # ---- its shadow on the paper: a pale grey-violet wash with a hard edge, laid last
    if shadow:
        d = 2 if big else 1
        down = edge & (ny > 0.35)
        cast = np.zeros((H, W), bool)
        for j in range(1, d + 2):
            cast |= P.shift(m, j // 2, j)                 # the form itself, pushed down-right: a solid patch
        cast &= ~m & (O == 0) & P.dilate(down, d + 1)
        cast &= ~(_nb4(m) & ~P.shift(m, 0, 1) & ~P.shift(m, -1, 0))
        sc_col = np.array((116, 100, 118), float)
        T[cast] = sc_col * 0.3 + paper * 0.7
        O[cast] = 0.3
        ce = cast & ~P.shift(cast, 0, 1) & (run_n > -0.4)
        T[ce] = sc_col * 0.42 + paper * 0.58
        O[ce] = 0.42
    # ---- compose: ink under the wash takes a breath of its colour
    inkO &= ~(SPARK & ~edge & ~inner & (~lines if lines is not None else True))
    pig = _over(T, O, paper)
    res = np.zeros((H, W, 4))
    res[..., :3] = pig
    res[..., 3] = O * 255
    under = inkO & (O > 0)
    tint = np.where(under[..., None], T, ink)
    res[inkO, :3] = (ink * 0.88 + tint * 0.12)[inkO]
    res[inkO, 3] = 255
    out = _palette(res, palette)
    return out


def _palette(res, n):
    """Snap to a small palette: alpha to a few levels, colour by median cut per level."""
    from PIL import Image
    H, W = res.shape[:2]
    a = res[..., 3]
    lv = np.array([0, 72, 102, 128, 166, 196, 224, 255], float)
    ai = np.abs(a[..., None] - lv).argmin(-1)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., 3] = lv[ai].astype(np.uint8)
    m = out[..., 3] > 0
    if m.sum() < 2:
        return out
    ys, xs = np.nonzero(m)
    strip = np.clip(res[ys, xs, :3], 0, 255).astype(np.uint8)[None]
    im = Image.fromarray(strip, 'RGB').quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(im.getpalette()[:3 * n]).reshape(-1, 3)
    out[ys, xs, :3] = pal[np.array(im)[0]]
    return out


def over(dst, src, x=0, y=0):
    """Alpha-composite RGBA src onto RGBA dst (in place) at (x, y)."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    d = dst[y0:y1, x0:x1].astype(float)
    sa = s[..., 3:4] / 255
    da = d[..., 3:4] / 255
    oa = sa + da * (1 - sa)
    oc = (s[..., :3] * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1, :3] = np.clip(oc, 0, 255).astype(np.uint8)
    dst[y0:y1, x0:x1, 3] = np.clip(oa[..., 0] * 255, 0, 255).astype(np.uint8)
    return dst


# ===================================================================================== the camellia branch
def _petal(cx, cy, ang, ln, wd, cup=0.0, notch=0.12, n=22):
    """A camellia petal as a plate-coordinate polygon: narrow at the heart, broad and rounded at the
    lip with a shallow notch; ang = the way it points (radians); cup bends its sides inward."""
    pts = []
    for i in range(n + 1):
        t = i / n                                    # 0..1 round the petal, from one side to the other
        th = math.pi * (t - 0.5)                     # -90..90 degrees across the lip
        r = ln * (0.55 + 0.45 * math.cos(th) ** 0.6) * (1 - notch * math.exp(-(th / 0.22) ** 2))
        w = wd * math.sin(th) * (1 - cup * math.cos(th))
        x, y = r * math.cos(th * 0.3), w
        c, s = math.cos(ang), math.sin(ang)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    pts.append((cx, cy))
    return pts


def camellia_raw(W, H, seed=7):
    """A spray of the tea plant (Camellia sinensis) painted lit, ready to be drawn in pen and wash:
    a woody twig rising from the lower left, two leathery serrated leaves, a fat bud at the tip and
    one open blossom (five broad white petals round a dense boss of yellow stamens). Returns
    (raw RGBA, form map, petal form ids, the boss mask)."""
    import recipe_book_ingredients as I
    mode = f'emb{W}x{H}'
    I.SIZES[mode] = (W, H)
    pt = I.Pt(mode, (0, 0, 150, 150 * H / W), seed, 1)
    rng = pt.rng
    a = pt.a
    twig = P.bez((14, 136), (40, 112), (70, 86), (128, 34), n=50)
    side = P.bez((52, 100), (70, 104), (86, 108), (100, 104), n=20)
    I.tube(pt, twig, 2.6, 1.2, 'twig', 1, 4, rings=0)
    I.tube(pt, side, 1.4, 0.9, 'twig', 1, 4)
    # the leaves: one long leaf hanging off the side shoot, one rising behind the blossom
    I.leaf(pt, (98, 104), (146, 122), 11.5, 'sencha', 2, 6, bend=-0.18, serr=0.22, nserr=16, gloss=0.3,
           pucker=0.3)
    I.leaf(pt, (34, 118), (6, 74), 10, 'sencha', 2, 6, bend=0.2, serr=0.2, nserr=14, gloss=0.25, pucker=0.3)
    # the bud at the tip: green sepals cupping a pale tip
    bx, by = twig[-1]
    I.sphere(pt, bx + 3, by - 5, 6.5, 8.0, 'jasm', 1, 4, rot=0.6, spec=0.3)
    I.leaf(pt, (bx - 1, by + 2), (bx + 5, by - 7), 4.2, 'sencha', 3, 7, bend=0.2, veins=False, fold=0.2)
    I.leaf(pt, (bx - 1, by + 2), (bx - 3, by - 6), 3.4, 'sencha', 3, 7, bend=-0.2, veins=False, fold=0.2)
    # the open blossom, a little turned toward the lamp
    fx, fy = 72, 66
    order = [(-1.95, 25, 17), (-0.62, 26, 18), (0.72, 25, 17), (2.05, 24, 16), (3.25, 23, 15)]
    petals = []
    for k, (ang, ln, wd) in enumerate(order):
        ang += rng.uniform(-0.08, 0.08)
        I.blob(pt, _petal(fx, fy, ang, ln * rng.uniform(0.95, 1.04), wd, cup=0.15, notch=0.14),
               'jasm', 2, 4, dark=1, profile='round')
        petals.append(pt.rec_n)
    # the boss: filaments in a ring, anthers on top
    X, Y = P.grid(*pt.a.shape[1::-1])
    cx, cy = pt.p(fx + 1, fy)
    rp = pt.l(8.5)
    d = np.hypot(X - cx, Y - cy)
    # the cup: the petals' hollow round the boss is in their own shade, deepest on the side from the lamp
    th = np.arctan2(Y - cy, X - cx)
    pm = np.isin(pt.rec, petals)
    cupm = pm & (d < rp * (1.75 + 0.35 * np.cos(th - 0.8))) & (d >= rp * 0.9)
    P.put(a, cupm & (np.cos(th - 0.8) > -0.3), P.C('jasm', 2))
    P.put(a, cupm & (np.cos(th - 0.8) <= -0.3) & (d < rp * 1.3), P.C('jasm', 2))
    P.put(a, pm & (d < rp * 1.25) & (d >= rp * 0.9) & (np.cos(th - 0.8) > 0.2), P.C('jasm', 1))
    boss = d < rp
    P.put(a, boss, P.C('honey', 4))
    P.put(a, boss & (d > rp * 0.6) & ((X - cx) + (Y - cy) > 0), P.C('honey', 3))
    anth = np.zeros(boss.shape, bool)
    for i in range(int(26 * min(1, pt.k * 1.2))):
        t_ = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0.15, 0.95) * rp
        x, y = int(cx + math.cos(t_) * r0), int(cy + math.sin(t_) * r0 * 0.9)
        if 0 <= x < a.shape[1] - 1 and 0 <= y < a.shape[0] - 1:
            lit = (math.cos(t_) + math.sin(t_)) < 0
            a[y, x, :3] = P.C('honey', 6 if lit else 5)
            a[y, x, 3] = 255
            anth[y, x] = True
    P.put(a, d < rp * 0.22, P.C('sencha', 6))           # the green pistil in the heart
    pt.rec_n += 1
    pt.rec[boss | anth] = pt.rec_n
    raw = P.finish(pt.a, 2, 1, 1)
    return raw, pt.rec, petals, boss | anth


def _front_lines(fm, m, ids):
    """The outline of each of the forms ids where it lies over a form drawn before it (or the paper)."""
    line = np.zeros(m.shape, bool)
    sel = np.isin(fm, ids)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = _sh(fm, dx, dy)
        qm = _sh(m, dx, dy)
        line |= sel & m & (~qm | (q < fm))
    return line


def camellia_ink(W, H, k=0.9, seed=7):
    """The camellia spray drawn in pen and wash, W x H (the title-page crest): each petal outlined where
    it lies over the one behind, a few strokes of its veins, the boss stippled."""
    raw, fm, petals, boss = camellia_raw(W, H, seed)
    m = raw[..., 3] == 255
    pm = np.isin(fm, petals)
    lines = _front_lines(fm, m, petals) & ~boss
    # veins: two or three fine strokes from the heart out along each petal, broken
    rr = random.Random(seed)
    H_, W_ = m.shape
    ys, xs = np.nonzero(boss)
    cx, cy = xs.mean(), ys.mean()
    for pid in petals:
        py, px = np.nonzero(fm == pid)
        if len(px) < 20:
            continue
        far = np.argmax((px - cx) ** 2 + (py - cy) ** 2)
        tx, ty = px[far], py[far]
        for j in range(rr.choice((2, 3))):
            off = rr.uniform(-0.35, 0.35)
            dx, dy = tx - cx, ty - cy
            ex, ey = cx + dx * 0.78 - dy * off * 0.5, cy + dy * 0.78 + dx * off * 0.5
            for u in np.linspace(0.42, 1.0, 24):
                if rr.random() < 0.18:
                    continue
                x = int(round(cx + (ex - cx) * u + math.sin(u * 3 + j) * 0.6))
                y = int(round(cy + (ey - cy) * u))
                if 0 <= x < W_ and 0 <= y < H_ and fm[y, x] == pid:
                    lines[y, x] = True
    return inkwash(raw, k, seed + 1, parts=fm, pure=True, quiet=('jasm', 'honey'), lines=lines, plain=pm)


def camellia_lines(W, H, seed=7):
    """The camellia as a finisher tools it into leather: the outline of every form (each petal, leaf,
    the bud, the twig), the leaves' midribs, the ring of the stamen boss; one line wide, as the fillet
    and the small tools leave it. Returns a bool mask."""
    raw, fm, petals, boss = camellia_raw(W, H, seed)
    m = raw[..., 3] == 255
    m &= _nb4(m) | (_sh(m, 1, 0) & _sh(m, -1, 0))
    line = m & _nb4(~m)
    ids = [int(i) for i in np.unique(fm[m]) if i]
    line |= _front_lines(fm, m, ids) & ~(boss & ~_nb4(~boss))
    H_, W_ = m.shape
    X, Y = np.meshgrid(np.arange(W_), np.arange(H_))
    k = W / 150
    for (b, t, bend) in (((98, 104), (146, 122), -0.18), ((34, 118), (6, 74), 0.2)):
        mx, my = (b[0] + t[0]) / 2, (b[1] + t[1]) / 2
        nx, ny = -(t[1] - b[1]), (t[0] - b[0])
        c = (mx + nx * bend * 0.5, my + ny * bend * 0.5)
        for u in np.linspace(0.05, 0.85, 60):
            x = (1 - u) ** 2 * b[0] + 2 * (1 - u) * u * c[0] + u * u * t[0]
            y = (1 - u) ** 2 * b[1] + 2 * (1 - u) * u * c[1] + u * u * t[1]
            xi, yi = int(round(x * k)), int(round(y * k))
            if 0 <= xi < W_ and 0 <= yi < H_ and m[yi, xi]:
                line[yi, xi] = True
    # the boss: a ring of small dots (a dotted roll), the way a finisher would tool stamens
    ys, xs = np.nonzero(boss)
    line[boss & ((xs.mean() - X) ** 2 + (ys.mean() - Y) ** 2 < 2) ] = True
    bd = boss & ((X + Y) % 3 == 0) & ((X - Y) % 3 == 0)
    line |= bd
    return line


# ===================================================================================== pictograms
def _arcpts(cx, cy, rx, ry, a0, a1, n=16):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def _bz(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


PICTO_WASH = {
    'quill': (226, 214, 190), 'leaf': (120, 156, 70), 'blossom': (232, 170, 168), 'root': (196, 150, 104), 'cup': (122, 150, 128),
    'flame': (232, 140, 60), 'moon': (236, 214, 140), 'sun': (240, 196, 92), 'stone': (160, 150, 140),
    'drop': (120, 160, 196), 'seal': (168, 44, 36), 'clock': (226, 206, 162), 'thermo': (204, 92, 70),
}


def pictogram(name, S=13, seed=0, ink=None):
    """A small pen drawing for an icon: a few quick strokes with a dip pen (each with its own weight,
    landing heavier and lifting thin), a little watercolour dropped inside some of them. Returns
    (RGBA, mask of the full-ink pixels)."""
    import recipe_book_brush as BR
    rng = random.Random(zlib_crc(name) + seed)
    ink = ink or P.C('sepia', 1)
    light = tuple(int(v) for v in np.array(ink) * 0.45 + np.array((226, 206, 166)) * 0.55)
    a = P.canvas(S, S)
    c = S / 2
    strokes, fills = [], []
    X, Y = P.grid(S, S)
    if name == 'leaf':
        strokes = [_bz((2.0, 11.0), (2.4, 3.0), (11.4, 1.6), 18), _bz((2.0, 11.0), (10.0, 10.4), (11.4, 1.6), 18),
                   _bz((3.2, 9.8), (6.5, 6.6), (9.6, 3.6), 10), [(0.8, 12.2), (2.6, 10.4)]]
        fills = [P.poly(S, S, strokes[0] + strokes[1][::-1])]
    elif name == 'blossom':
        for k in range(5):
            t = -90 + k * 72 + rng.uniform(-6, 6)
            px, py = c + math.cos(math.radians(t)) * 3.3, c + math.sin(math.radians(t)) * 3.3
            strokes.append(_arcpts(px, py, 2.3, 2.3, t - 120, t + 120, 10))
        fills = [np.hypot(X - c, Y - c) < 5.0]
        P.put(a, np.hypot(X - c, Y - c) < 1.3, (214, 160, 60))
    elif name == 'root':
        strokes = [_bz((6.8, 0.8), (7.6, 6.0), (5.2, 12.2), 14), _bz((6.9, 5.2), (9.6, 7.0), (11.4, 10.6), 10),
                   _bz((6.4, 7.4), (3.6, 8.2), (1.6, 11.0), 10), [(5.8, 10.0), (4.2, 11.6)], [(9.2, 8.2), (10.6, 7.4)]]
        fills = [P.stroke(S + 2, S + 2, _bz((6.8, 0.8), (7.6, 6.0), (5.2, 12.2), 14), 2)[1:-1, 1:-1]]
    elif name == 'cup':
        strokes = [_arcpts(c, 3.6, 4.8, 1.4, 180, 540, 22), _bz((1.8, 3.8), (2.0, 10.4), (5.0, 11.2), 10),
                   _bz((11.2, 3.8), (11.0, 10.4), (8.0, 11.2), 10), [(4.6, 11.4), (8.4, 11.3)]]
        fills = [P.poly(S, S, [(1.8, 3.8), (2.0, 10.4), (5.0, 11.2), (8.0, 11.2), (11.0, 10.4), (11.2, 3.8)])]
    elif name == 'quill':
        strokes = [_bz((1.2, 12.0), (5.0, 7.0), (11.8, 1.0), 14), _bz((3.6, 8.2), (4.6, 1.8), (11.8, 1.0), 12),
                   [(5.6, 6.8), (7.0, 6.6)], [(7.4, 4.6), (9.2, 4.2)]]
        fills = [P.poly(S, S, _bz((3.6, 8.2), (4.6, 1.8), (11.8, 1.0), 12) + _bz((11.8, 1.0), (7.0, 6.0), (3.6, 8.2), 8))]
    elif name == 'clock':
        strokes = [_arcpts(c, c, 4.9, 4.7, -70, 300, 26), [(c, c), (c - 0.2, c - 3.2)], [(c, c), (c + 2.4, c + 1.0)]]
        fills = [np.hypot(X - c, Y - c) < 4.6]
    elif name == 'thermo':
        strokes = [_bz((5.0, 9.2), (4.8, 4.0), (5.2, 1.4), 10), _bz((5.2, 1.4), (6.6, 0.4), (7.8, 1.4), 6),
                   _bz((7.8, 1.4), (8.2, 5.0), (8.0, 9.2), 10), _arcpts(6.5, 10.4, 2.6, 2.2, -50, 230, 14),
                   [(8.6, 3.4), (9.8, 3.4)], [(8.6, 5.4), (9.6, 5.4)], [(8.6, 7.4), (9.8, 7.4)]]
        fills = [np.hypot(X - 6.5, Y - 10.4) < 2.2, (np.abs(X - 6.5) < 1.0) & (Y > 5.0) & (Y < 10)]
    elif name == 'flame':
        strokes = [_bz((6.5, 12.2), (0.4, 9.0), (5.6, 0.6), 16), _bz((5.6, 0.6), (7.0, 4.6), (9.0, 4.0), 8),
                   _bz((9.0, 4.0), (12.6, 9.0), (6.5, 12.2), 12), _bz((6.4, 10.8), (4.2, 8.6), (6.4, 6.2), 8)]
        fills = [P.poly(S, S, strokes[0] + strokes[1] + strokes[2])]
    elif name == 'moon':
        strokes = [_arcpts(c, c, 5.0, 5.0, 60, 300, 22), _bz((c + 2.5, c - 4.3), (c - 1.6, c), (c + 2.5, c + 4.3), 12)]
        fills = [(np.hypot(X - c, Y - c) < 5.0) & (np.hypot(X - c - 3.4, Y - c) > 3.6)]
    elif name == 'sun':
        strokes = [_arcpts(c, c, 2.8, 2.8, -20, 345, 16)]
        for k in range(8):
            t = math.radians(k * 45 + rng.uniform(-8, 8))
            r0, r1 = 4.2, 4.2 + rng.uniform(1.4, 2.3)
            strokes.append([(c + math.cos(t) * r0, c + math.sin(t) * r0), (c + math.cos(t) * r1, c + math.sin(t) * r1)])
        fills = [np.hypot(X - c, Y - c) < 2.8]
    elif name == 'stone':
        pts = [(1.6, 8.6), (2.4, 4.6), (6.0, 2.8), (10.2, 3.8), (11.6, 7.6), (9.6, 10.6), (4.4, 10.8), (1.6, 8.6)]
        strokes = [P.resample(np.asarray(pts, float), 0.5).tolist(), [(7.6, 4.6), (6.8, 6.8)],
                   [(8.4, 9.4), (10.0, 8.2)], [(9.0, 9.8), (10.4, 9.0)]]
        fills = [P.poly(S, S, pts)]
    elif name == 'drop':
        strokes = [_bz((6.5, 0.8), (1.0, 7.2), (4.0, 11.0), 12), _bz((4.0, 11.0), (7.6, 13.0), (10.0, 9.4), 8),
                   _bz((10.0, 9.4), (11.0, 6.2), (6.5, 0.8), 10)]
        fills = [P.poly(S, S, strokes[0] + strokes[1] + strokes[2])]
    elif name == 'arrow':
        strokes = [_bz((0.8, 6.8), (5.0, 5.8), (11.6, 6.4), 12), [(11.6, 6.4), (8.4, 3.6)], [(11.6, 6.4), (8.8, 9.4)]]
    elif name == 'plus':
        strokes = [[(2.0, 6.8), (11.0, 6.2)], [(6.2, 2.0), (6.8, 11.0)]]
    elif name == 'seal':
        rr = 5.0 + 0.5 * P.vnoise(S, S, 2.0, rng, 1)
        blob = np.hypot(X - c, Y - c) < rr
        P.put(a, blob, P.C('rubric', 2))
        P.put(a, blob & ~P.erode(blob, 1), P.C('rubric', 1))
        P.put(a, blob & (np.hypot(X - c + 1.6, Y - c + 1.6) < 1.6), P.C('rubric', 3))
        strokes = [_bz((c - 2.2, c + 2.4), (c - 1.0, c - 1.4), (c + 2.4, c - 2.4), 8), _bz((c - 2.2, c + 2.4), (c + 1.8, c + 1.0), (c + 2.4, c - 2.4), 8)]
        ink = P.C('rubric', 0)
        light = P.C('rubric', 1)
    elif name == 'ring':
        strokes = [_arcpts(c, c, 4.8, 4.6, -100, 230, 24)]
    wash = PICTO_WASH.get(name)
    if wash and fills:
        f = np.zeros((S, S), bool)
        for q in fills:
            f |= q
        # a drop of colour, not a fill: it misses an edge and pools on one side
        f &= ~((P.vnoise(S, S, 2.2, rng, 1) > 0.45) & ~P.erode(f, 1))
        col = np.array(wash, float) * 0.55 + np.array((236, 222, 186)) * 0.45
        P.put(a, f, tuple(int(v) for v in col))
        P.put(a, f & ~P.erode(f, 1) & (X + Y > S), tuple(int(v) for v in np.array(wash) * 0.8 + np.array((236, 222, 186)) * 0.2))
    for st in strokes:
        if len(st) < 2:
            continue
        BR.ink_path(a, st, rng, ink, rng.uniform(1.15, 1.45), rng.uniform(0.9, 1.05), 0.15, light=light, ss=4)
    full = np.all(a[..., :3] == np.array(ink, np.uint8), -1) & (a[..., 3] == 255)
    return a, full


def zlib_crc(s):
    import zlib
    return zlib.crc32(s.encode()) % 9973


# ===================================================================================== the flavour blossom
def flavour_blossom(profile, ramp, lo, hi, R=30, seed=1, grow=None):
    """The ingredient's character as a blossom drawn in pen and wash: five petals on the five axes
    (warmth, calm, brightness, earth, sweetness, clockwise from the top), each petal as long as its
    value and washed deeper the stronger it is, round a stippled heart. No guides, no grid. Returns
    (ink RGBA, wash RGBA), each (2R+13) square, the heart at the centre."""
    import recipe_book_ingredients as I
    N = 2 * R + 13
    mode = f'chart{N}'
    I.SIZES[mode] = (N, N)
    pt = I.Pt(mode, (0, 0, N, N), seed, 0)
    rng = pt.rng
    c = N / 2
    order = sorted(range(5), key=lambda k: -profile[k])          # the longest petals lie at the back
    petals = []
    for k in order:
        v = profile[k]
        ang = math.radians(-90 + k * 72 + rng.uniform(-4, 4))
        ln = 6 + (R - 6) * v / 5 + rng.uniform(-0.8, 0.8)
        if grow is not None:
            # opening: the petal as far out as its spring has carried it (it may overshoot)
            ln *= grow[k]
            if ln < 2.5:
                continue
        wd = min(8.2, 2.8 + ln * 0.24)
        nr = len(P.R(ramp))
        sh = 2 - int(round(v / 5 * 3))                       # a weak quality: a paler wash
        l_, h_ = max(0, min(nr - 2, lo + sh)), max(1, min(nr - 1, hi + sh))
        I.blob(pt, _petal(c, c, ang, ln, wd, cup=0.12, notch=0.12 if v > 1 else 0.0), ramp,
               l_, h_, dark=1, profile='round')
        petals.append(pt.rec_n)
    X, Y = P.grid(N, N)
    d = np.hypot(X - c, Y - c)
    heart = d < 3.2
    a = pt.a
    P.put(a, heart, P.C('honey', 4))
    P.put(a, heart & ((X - c) + (Y - c) > 1), P.C('honey', 3))
    pt.rec_n += 1
    pt.rec[heart] = pt.rec_n
    raw = P.finish(a, 2, 1, 1)
    m = raw[..., 3] == 255
    lines = _front_lines(pt.rec, m, petals) & ~heart
    # a few strokes of the pen in each petal, out from the heart (its veins)
    for pid in petals:
        py, px = np.nonzero(pt.rec == pid)
        if len(px) < 30:
            continue
        far = np.argmax((px - c) ** 2 + (py - c) ** 2)
        tx, ty = px[far], py[far]
        for j in range(rng.choice((1, 2))):
            off = rng.uniform(-0.3, 0.3)
            dx, dy = tx - c, ty - c
            for u in np.linspace(0.32, 0.7 + 0.15 * rng.random(), 16):
                x = int(round(c + dx * u - dy * off * u))
                y = int(round(c + dy * u + dx * off * u))
                if 0 <= x < N and 0 <= y < N and pt.rec[y, x] == pid and rng.random() > 0.12:
                    lines[y, x] = True
    out = inkwash(raw, 0.7, seed + 3, parts=pt.rec, pure=True, quiet=(ramp, 'honey'), lines=lines,
                  plain=np.isin(pt.rec, petals), shadow=False)
    # the heart: stippled with the pen
    st = heart & ((X.astype(int) + 2 * Y.astype(int)) % 3 == 0) & (rng.random() < 2)
    out[st & (out[..., 3] < 255), :3] = INK_H
    out[st, 3] = 255
    ink = out.copy()
    ink[out[..., 3] < 255] = 0
    wash = out.copy()
    wash[out[..., 3] == 255] = 0
    return ink, wash


# ===================================================================================== pen flourishes
NFLOURISH = 8


def flourish(kind, seed=0, W=100, H=13, col=None):
    """A divider written with the pen in one or two movements, different on every page: a swelling
    stroke that lands thin, presses in the middle and lifts thin, with a curl, a loop, a small leaf or
    a flick of the wrist after it (kind 0..7). Never symmetric. Returns RGBA W x H."""
    import recipe_book_brush as BR
    rng = random.Random(9173 + kind * 31 + seed)
    col = col or P.C('sepia', 2)
    light = tuple(int(v) for v in np.array(col) * 0.68 + np.array((226, 206, 166)) * 0.32)
    a = P.canvas(W, H)
    cy = H / 2
    L = rng.uniform(64, 88)
    x0 = (W - L) / 2 + rng.uniform(-5, 5)
    x1 = x0 + L

    def swell(top=1.9, base=0.55):
        p1 = rng.uniform(0.35, 0.6)
        def f(u):
            u = np.asarray(u, float)
            w = np.where(u < p1, u / (2 * p1), 0.5 + (u - p1) / (2 * (1 - p1)))
            return base + (top - base) * np.maximum(0.0, np.sin(math.pi * np.minimum(1, w))) ** 1.4
        return f

    def wave(xa, xb, amp, ph, n=40):
        return [(xa + (xb - xa) * t, cy + amp * math.sin(t * math.pi * rng.uniform(1.6, 2.2) + ph)) for t in np.linspace(0, 1, n)]

    main = wave(x0, x1, rng.uniform(0.35, 0.8), rng.uniform(0, 3))
    if kind == 1:                                     # a small loop at the end
        ex, ey = main[-1]
        main += [(ex + 2.6 * math.sin(t), ey - 2.4 + 2.4 * math.cos(t)) for t in np.linspace(0, 2 * math.pi * 0.85, 14)]
    elif kind == 2:                                   # a curl to start
        sx, sy = main[0]
        main = [(sx + 2.4 * math.cos(t), sy - 2.4 * math.sin(t) - 0.5) for t in np.linspace(-math.pi * 0.9, math.pi * 0.95, 14)][::-1][:-1] + main
    elif kind == 5:                                   # a little leaf where it ends
        ex, ey = main[-1]
        leaf = [(ex + t * 6, ey - math.sin(t * math.pi) * 2.2) for t in np.linspace(0, 1, 10)]
        leaf += [(ex + 6 - t * 6, ey + math.sin(t * math.pi) * 1.4) for t in np.linspace(0, 1, 10)]
        BR.ink_path(a, leaf, rng, col, 1.2, 1.0, 0.05, light=light)
    elif kind == 6:                                   # rises and hooks down
        main = [(x, y - (x - x0) / L * 2.0) for x, y in main]
        ex, ey = main[-1]
        main += [(ex + 2.2 * math.sin(t), ey + 2.2 - 2.2 * math.cos(t)) for t in np.linspace(0, math.pi * 0.9, 8)]
    elif kind == 7:                                   # a knot of the pen in the middle
        mx = x0 + L * rng.uniform(0.4, 0.6)
        knot = [(mx + 2.4 * math.sin(t) - 1.2 * t / 6.28, cy - 2.2 + 2.2 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 16)]
        BR.ink_path(a, knot, rng, col, 1.3, 1.0, 0.05, light=light)
    BR.ink_path(a, main, rng, col, 1.6, 1.0, 0.12, light=light, pressure=swell())
    if kind == 3:                                     # a quick second flick under the first
        xa = x0 + L * rng.uniform(0.35, 0.55)
        BR.ink_path(a, wave(xa, xa + L * 0.35, 0.6, 1.0, 16), rng, col, 1.2, 0.8, 0.1, light=light,
                    pressure=swell(1.3, 0.5))
    if kind == 4:                                     # a dot of the pen after it
        ex, ey = main[-1]
        dx = int(ex + rng.uniform(4, 6))
        if dx + 1 < W:
            a[int(cy) - 1:int(cy) + 1, dx:dx + 2, :3] = col
            a[int(cy) - 1:int(cy) + 1, dx:dx + 2, 3] = 255
    if kind == 0:                                     # the plain stroke: a blot where the pen landed
        sx, sy = main[0]
        a[int(sy), int(sx), :3] = col
        a[int(sy), int(sx), 3] = 255
    return a
