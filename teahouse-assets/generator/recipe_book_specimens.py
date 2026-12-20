"""Specimen plates repainted for the ledger: the processed teas (sencha needles, matcha in its dish,
hojicha, red tea) as tidy arrangements of distinct leaves, each leaf a lit twisted ribbon with its own
outline and a contact shadow on whatever lies beneath it.

Same conventions as recipe_book_ingredients: plate coordinates 0..150, painted natively per size
through a Pt mapping, top-left light, hue-shifted ramps, finished with selout by the caller.
"""
import math
import random

import numpy as np

import recipe_book_paint as P


# ======================================================================================= primitives
def ribbon(pt, pts, width, ramp, lo, hi, twist=1.0, phase=0.0, taper=0.55, curl=0.7, gloss=0.0,
           dark=1, shade=True, min_w=0.55, tip=None, crumple=0.0, midrib=0, mottle=0, seed=0):
    """A rolled or twisted tea leaf: a narrow strip along `pts` (plate coords) whose face turns about
    its own axis `twist` half-turns from end to end. Where the face turns edge-on the strip pinches,
    and each facet is lit by the top-left light, so the twist reads as alternating light and dark
    segments. `tip` = (ramp, lo, hi, frac): the last `frac` of the length in another ramp (a downy bud).
    Returns the mask. Pixels it covers that were already painted get a one-step contact shadow first."""
    a = pt.a
    H, W = a.shape[:2]
    pp = P.resample(np.array(pt.ps(pts), float), 0.3)
    n = len(pp)
    if n < 3:
        return np.zeros((H, W), bool)
    t = np.linspace(0, 1, n)
    tang = np.gradient(pp, axis=0)
    tang /= np.maximum(1e-6, np.linalg.norm(tang, axis=1, keepdims=True))
    ang = phase + math.pi * twist * t
    w0 = pt.l(width, 0.6)
    wt = w0 * np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** taper * (0.28 + 0.72 * np.abs(np.cos(ang)))
    if crumple:
        r_ = random.Random(seed)
        p1, p2 = r_.uniform(0, 6), r_.uniform(0, 6)
        wt = wt * (1 + crumple * (0.6 * np.sin(17 * t + p1) + 0.4 * np.sin(29 * t + p2)))
    wt = np.maximum(wt, min_w)
    pad = int(w0 * (1 + crumple)) + 3
    x0, y0 = int(max(0, pp[:, 0].min() - pad)), int(max(0, pp[:, 1].min() - pad))
    x1, y1 = int(min(W, pp[:, 0].max() + pad)), int(min(H, pp[:, 1].max() + pad))
    if x1 <= x0 or y1 <= y0:
        return np.zeros((H, W), bool)
    X, Y = P.grid(x1 - x0, y1 - y0)
    X += x0
    Y += y0
    dx = X[..., None] - pp[None, None, :, 0]
    dy = Y[..., None] - pp[None, None, :, 1]
    i = np.argmin(dx * dx + dy * dy, axis=2)
    ddx = np.take_along_axis(dx, i[..., None], 2)[..., 0]
    ddy = np.take_along_axis(dy, i[..., None], 2)[..., 0]
    tx, ty = tang[i, 0], tang[i, 1]
    s = ddx * (-ty) + ddy * tx
    along = ddx * tx + ddy * ty
    w = wt[i]
    inside = (np.abs(s) <= w) & (np.abs(along) < 0.9)
    # face normal turns about the tangent; the across direction bends it (the strip is rolled, convex)
    th = ang[i]
    px, py = -ty, tx                                     # screen perpendicular
    fz, fp = np.cos(th), np.sin(th)
    flip = fz < 0                                        # we see the other face: same lighting rules
    fz, fp = np.where(flip, -fz, fz), np.where(flip, -fp, fp)
    acr = np.clip(s / np.maximum(w, 0.5), -1, 1)
    bz, bp = -fp, fz                                     # the across direction on the strip surface
    nz = fz + curl * acr * bz
    npp = fp + curl * acr * bp
    nx, ny = npp * px, npp * py
    nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    L = P.LIGHT
    lv = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nl, 0, 1)
    v = 0.06 + 0.98 * lv ** 1.15
    if shade:
        v -= 0.10 * flip                                 # the leaf's underside is duller
    rgb, idx = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi)
    full = np.zeros((H, W), bool)
    full[y0:y1, x0:x1] = inside
    # contact shadow on what is already there (another leaf, the dish), down and right of this one
    under = P.shift(full, 1, 1) & ~full & (a[..., 3] == 255)
    P.shift_ramp(a, under, -1)
    sub = a[y0:y1, x0:x1]
    sub[inside, :3] = rgb[inside]
    sub[inside, 3] = 255
    tt = t[i]
    if mottle and w0 > 2:
        r_ = random.Random(seed + 7)
        mz = np.sin(X * 0.9 + r_.uniform(0, 6)) * np.sin(Y * 0.7 + r_.uniform(0, 6)) + np.sin((X + Y) * 0.45 + r_.uniform(0, 6))
        mm = inside & (mz > 1.0)
        sub[mm, :3] = np.array([P.step_rgb(tuple(c), mottle) for c in sub[mm, :3]]).reshape(-1, 3) if mm.any() else sub[mm, :3]
    if midrib and w0 >= 2.5:
        mr = inside & (np.abs(s) < 0.5) & (tt > 0.06) & (tt < 0.9) & (w > 1.6)
        if mr.any():
            sub[mr, :3] = np.array([P.step_rgb(tuple(c), midrib) for c in sub[mr, :3]]).reshape(-1, 3)
    if tip:
        tr, tlo, thi, frac = tip
        tm = inside & (tt > 1 - frac)
        trgb, _ = P.quant(np.clip(v + 0.12, 0, 0.999), tr, tlo, thi)
        sub[tm, :3] = trgb[tm]
    if gloss:
        hv = np.array(L) + np.array([0, 0, 1.0])
        hv /= np.linalg.norm(hv)
        sp = np.clip((nx * hv[0] + ny * hv[1] + nz * hv[2]) / nl, 0, 1) ** 30
        gm = inside & (sp > 1 - gloss)
        sub[gm, :3] = P.R(ramp)[min(len(P.R(ramp)) - 1, hi + 1)]
    P.inner_outline(a, full, dark, 0)
    return full


def leaf_path(cx, cy, ang, ln, bend, wave=0.0, k=18):
    """Points of a gently bowed (and optionally wavy) leaf axis centred on (cx, cy)."""
    pts = []
    c, s = math.cos(ang), math.sin(ang)
    for j in range(k):
        u = j / (k - 1) - 0.5
        off = bend * (1 - (2 * u) ** 2) + wave * math.sin(u * 2 * math.pi * 1.5)
        pts.append((cx + c * u * ln - s * off, cy + s * u * ln + c * off))
    return pts


def mound(rng, n, cx, base_y, rx, h, min_d, tries=4000, power=0.9):
    """Leaf centres filling a low mound, at least min_d apart (no clumps), sorted back to front."""
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        u = rng.uniform(-1, 1)
        top = base_y - h * (1 - abs(u) ** 1.8) ** power
        y = rng.uniform(top, base_y)
        x = cx + u * rx
        if all((x - q[0]) ** 2 + ((y - q[1]) * 1.5) ** 2 > min_d ** 2 for q in out):
            out.append((x, y))
    out.sort(key=lambda q: q[1])
    return out


def cluster(rng, n, cx, cy, rx, ry, min_d, tries=6000):
    """Centres spread evenly over an oval, at least min_d apart, sorted back to front."""
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        a_, r_ = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
        x, y = cx + math.cos(a_) * r_ * rx, cy + math.sin(a_) * r_ * ry
        if all((x - q[0]) ** 2 + (y - q[1]) ** 2 > min_d ** 2 for q in out):
            out.append((x, y))
    out.sort(key=lambda q: q[1])
    return out


# ======================================================================================= teas
def sencha(pt):
    """A fresh shoot (bud and two leaves) beside a neat mound of the finished, needle-rolled tea."""
    from recipe_book_ingredients import leaf, tube
    rng = random.Random(11)
    a = pt.a
    # the shoot, lying on the paper, its stem toward the lower left
    stem = P.bez((22, 142), (30, 112), (44, 74), (60, 34), n=50)
    leaf(pt, (36, 102), (6, 74), 13, 'sencha', 1, 5, bend=-0.14, serr=0.2, nserr=14, gloss=0.25, pucker=0.4)
    leaf(pt, (42, 82), (88, 70), 14, 'sencha', 1, 5, bend=0.16, serr=0.2, nserr=14, gloss=0.3, pucker=0.4)
    tube(pt, stem, 2.4, 1.2, 'sencha', 2, 5)
    leaf(pt, (54, 50), (22, 26), 9, 'sencha', 2, 6, bend=0.16, serr=0.16, nserr=12, gloss=0.2)
    leaf(pt, (59, 38), (88, 22), 7.5, 'sencha', 3, 7, bend=-0.18, serr=0.14, nserr=10)
    bud = leaf(pt, (60, 34), (66, 6), 3.4, 'matcha', 3, 6, bend=0.12, veins=False, fold=0.2, shape=0.6)
    if pt.k > 0.4:
        ys, xs = np.nonzero(P.edge_of(bud))
        for y, x in zip(ys, xs):
            if rng.random() < 0.45:
                a[y, x, :3] = P.C('jasm', 3)
    # the finished tea: dark glossy needles, each rolled tight along its length, loosely crossed
    for k, (x, y) in enumerate(cluster(rng, 17, 106, 122, 32, 20, 7.5)):
        ang = -0.3 + rng.uniform(-0.28, 0.28) + (0.95 if k % 6 == 4 else 0.0)
        ribbon(pt, leaf_path(x, y, ang, rng.uniform(24, 30), rng.uniform(-1.6, 1.6)), 2.1, 'sencha', 0, 4,
               twist=rng.uniform(0.25, 0.5), phase=rng.uniform(0, 1), taper=0.4, gloss=0.3, curl=0.95)


def matcha(pt):
    """A heap of fine powder in a small tenmoku dish (dark iron glaze breaking to rust at the lip), the
    bamboo scoop resting on the rim with its tip in the powder."""
    from recipe_book_ingredients import heap
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    L = P.LIGHT
    cx, cy = pt.p(68, 78)                     # rim centre
    rx = pt.l(50)
    TILT = 0.5                                # ellipse ratio: looking down at the table at ~30 deg
    ry = rx * TILT
    depth = pt.l(30)
    prof = lambda z: rx * (1 - 0.42 * z ** 1.35)
    # ---- the outer wall: stacked ellipses from the foot up to the rim (z = 1 foot, 0 rim)
    zmap = np.full((H, W), -1.0)
    for k in range(60, -1, -1):
        z = k / 60
        r = prof(z)
        zmap[P.ellipse(W, H, cx, cy + depth * z, r, r * TILT)] = z
    body = zmap >= 0
    zr = np.clip(zmap, 0, 1)
    rz = prof(zr)
    u = np.clip((X - cx) / np.maximum(rz, 1), -1, 1)
    flare = 0.25 + 0.5 * zr                  # the wall tucks in toward the foot: its normal looks down
    nz = np.sqrt(np.clip(1 - u * u, 0, 1))
    n_ = np.dstack([u, flare, nz])
    n_ /= np.linalg.norm(n_, axis=2, keepdims=True)
    wv = np.clip(n_ @ L, 0, 1)
    rgb, _ = P.quant(np.clip(0.04 + 0.95 * wv, 0, 0.999), 'sepia', 0, 4)
    P.put(a, body, rgb)
    # glossy glaze: one clean vertical highlight on the lit side, a softer reflected light on the right
    hl = body & (zr > 0.16) & (zr < 0.66)
    P.put(a, hl & (np.abs(u + 0.55) < 0.05), P.C('sepia', 4))
    P.put(a, hl & (np.abs(u + 0.55) < 0.02) & (zr > 0.24) & (zr < 0.56), P.C('stone', 3))
    P.put(a, body & (u > 0.78) & (zr > 0.2) & (zr < 0.8), P.C('sepia', 2))
    # the glaze stops above the foot; bare clay ring and foot
    P.put(a, body & (zr > 0.86), P.C('fox', 1))
    P.put(a, body & (zr > 0.86) & (u < -0.2), P.C('fox', 2))
    P.put(a, body & (zr > 0.97), P.C('fox', 0))
    # ---- rim lip: the glaze thins and breaks to rust at the edge
    rim = P.ellipse(W, H, cx, cy, rx, ry)
    lw = pt.l(3.0, 1.2)
    inner = P.ellipse(W, H, cx, cy + pt.l(0.8), rx - lw, ry - lw * 0.7)
    lip = rim & ~inner
    ang = np.arctan2((Y - cy) / ry, (X - cx) / rx)
    lit = np.cos(ang + 2.25)
    P.put(a, lip, P.C('roast', 2))
    P.put(a, lip & (lit > 0.2), P.C('roast', 3))
    P.put(a, lip & (lit > 0.75), P.C('roast', 5))
    P.put(a, lip & (lit < -0.45), P.C('roast', 1))
    # ---- inside: concave, lit on the right-hand wall, the rim's shadow in the upper left
    iu = (X - cx) / (rx - lw)
    iv = (Y - cy) / (ry - lw * 0.7)
    inn = np.dstack([-iu * 0.8, -iv * 0.45, np.full_like(iu, 1.0)])
    inn /= np.linalg.norm(inn, axis=2, keepdims=True)
    ivv = 0.12 + 0.8 * np.clip(inn @ L, 0, 1) ** 1.3
    rgb, _ = P.quant(np.clip(ivv, 0, 0.999), 'sepia', 0, 3, dither=0.0)
    P.put(a, inner, rgb)
    rs = inner & ~P.shift(inner, int(round(pt.l(3, 1))), int(round(pt.l(3, 1))))
    P.put(a, rs, P.C('sepia', 0))
    # ---- the powder: a neat cone of vivid green standing above the rim
    hm = heap(pt, 62, 86, 28, 34, 'matcha', 1, 6, phi=0.7, grain=0.04, seed=5)
    P.shift_ramp(a, P.shift(hm, int(round(pt.l(4, 1))), int(round(pt.l(2, 1)))) & inner & ~hm, -1)
    P.inner_outline(a, hm, 1, 0)
    rng = random.Random(3)
    ys, xs = np.nonzero(hm & ~P.edge_of(hm))
    for y, x in zip(ys, xs):
        r = rng.random()
        if r < 0.045:
            a[y, x, :3] = P.step_rgb(tuple(a[y, x, :3]), 1)
        elif r < 0.08:
            a[y, x, :3] = P.step_rgb(tuple(a[y, x, :3]), -1)
    # ---- the chashaku: a slim bamboo scoop resting on the rim, its curled tip dipped in the powder
    scp = P.bez((144, 146), (126, 126), (106, 100), (90, 84), n=44)
    m = ribbon(pt, scp, 3.0, 'comb', 0, 4, twist=0.06, taper=0.05, curl=0.9, dark=1, shade=False)
    nxp, nyp = pt.p(124, 122)
    node = m & (np.abs((X - nxp) * 0.78 + (Y - nyp) * 0.62) < max(0.6, pt.l(1.0)))
    P.shift_ramp(a, node, -2)
    P.shift_ramp(a, P.shift(node, -1, 0) & m & ~node, 1)
    tipm = ribbon(pt, P.bez((91, 85), (85, 79), (81, 76), (81, 71), n=14), 2.7, 'comb', 1, 4,
                  twist=0.1, taper=0.2, curl=0.9, dark=1, shade=False)
    heap(pt, 83, 78, 5, 4, 'matcha', 2, 6, phi=0.7, grain=0.03, seed=9)
    sh = P.shift(m, int(round(pt.l(2, 1))), int(round(pt.l(3, 1)))) & ~m & ~tipm & (a[..., 3] == 255) & ~hm
    P.shift_ramp(a, sh, -1)


def _shadowed(pt, paint):
    """Run a painter that returns its mask; then drop a one-step contact shadow onto whatever it
    landed on (down and right of it)."""
    before = pt.a[..., 3] == 255
    m = paint()
    P.shift_ramp(pt.a, P.shift(m, 1, 1) & ~m & before, -1)
    return m


def hojicha(pt):
    """Roasted bancha: broad mature leaves, roasted flat and curled at the edges, chestnut to toast
    with a paler midrib, laid out loosely with a few pale roasted stems, every leaf whole."""
    from recipe_book_ingredients import leaf, tube
    rng = random.Random(29)
    spots = cluster(rng, 11, 75, 76, 44, 44, 17)
    for j, (x, y) in enumerate(spots):
        if j in (3, 8):
            pts = leaf_path(x, y, rng.uniform(-0.9, 0.9), rng.uniform(26, 32), rng.uniform(-1.5, 1.5))
            _shadowed(pt, lambda: tube(pt, pts, 2.0, 1.6, 'roast', 4, 7, rings=10, ring_dark=2))
            continue
        ang = -0.5 + rng.uniform(-0.9, 0.9) + (math.pi if j % 3 == 1 else 0.0)
        ln = rng.uniform(36, 44)
        b0 = (x - math.cos(ang) * ln / 2, y - math.sin(ang) * ln / 2)
        t0 = (x + math.cos(ang) * ln / 2, y + math.sin(ang) * ln / 2)
        lo = rng.choice((0, 1, 1, 2))
        _shadowed(pt, lambda: leaf(pt, b0, t0, rng.uniform(9.5, 11.5), 'roast', lo, lo + 4,
                                   bend=rng.uniform(-0.16, 0.16), serr=0.12, nserr=12, pucker=0.7, fold=0.9,
                                   curl_under=0.1, wilt=0.08, shape=0.7, vein_dark=True))


def red_tea(pt):
    """Red (black) tea: long wiry leaves, tightly twisted, near-black with a red-brown sheen, some
    ending in a downy golden tip, laid loosely crossed so each strand can be followed end to end."""
    rng = random.Random(37)
    for k, (x, y) in enumerate(cluster(rng, 19, 75, 76, 44, 46, 11.0)):
        ang = -0.5 + rng.uniform(-0.6, 0.6) + (1.2 if k % 3 == 2 else 0.0)
        tip = ('tip', 0, 4, 0.26) if rng.random() < 0.4 else None
        pts = leaf_path(x, y, ang, rng.uniform(36, 44), rng.uniform(-3, 3), rng.uniform(-1.0, 1.0))
        if rng.random() < 0.5:
            pts = pts[::-1]
        ribbon(pt, pts, 3.0, 'redtea', 0, 5, twist=rng.uniform(3.0, 4.2), phase=rng.uniform(0, 3),
               taper=0.4, curl=0.9, gloss=0.14, tip=tip)


def honey(pt):
    """A wedge of comb (crisp wax hexagons, most cells brimming, a few capped) and a wooden dipper
    lying in front of it, its grooved head coated and a thread of honey pooling on the paper."""
    from recipe_book_ingredients import tube, sphere
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    rng = random.Random(5)
    # ---- the comb slab, seen from above and a little in front: a cell face and a thin cut side
    face = [(14, 48), (44, 22), (96, 16), (124, 38), (118, 78), (70, 92), (22, 84)]
    fm = P.poly(W, H, pt.ps(face))
    thick = max(2, int(round(pt.l(8))))
    side = np.zeros((H, W), bool)
    for d in range(1, thick + 1):
        side |= P.shift(fm, 0, d)
    side &= ~fm
    sv = np.clip(0.3 + 0.4 * np.sin(X / max(1.0, pt.l(4.3)) * math.pi), 0, 0.999)
    rgb, _ = P.quant(sv, 'comb', 1, 3)
    P.put(a, side, rgb)
    P.put(a, side & ~P.shift(side, 0, 1), P.C('comb', 0))
    P.put(a, fm, P.C('comb', 4))
    # the cells: a true hexagonal lattice (pointy-top), walls of pale wax, most cells brimming with
    # honey (dark at the far wall where the wall shades it, a glint near the front), a few capped
    r = max(7.5, 4.6 / pt.k)                   # cell radius, plate units; never under ~4.6 px
    hx = r * math.sqrt(3)
    SQ = 0.86                                  # the face is seen a little from the front
    U = (X - pt.ox) / pt.k
    V = (Y - pt.oy) / pt.k / SQ
    best = np.full((H, W), 1e9)
    cxm = np.zeros((H, W))
    cym = np.zeros((H, W))
    key = np.zeros((H, W), int)
    for row in range(-2, int(150 / SQ / (1.5 * r)) + 3):
        for col in range(-2, int(150 / hx) + 3):
            px = 4 + col * hx + (row % 2) * hx / 2
            py = 4 + row * 1.5 * r
            d = (U - px) ** 2 + (V - py) ** 2
            m = d < best
            best[m] = d[m]
            cxm[m] = px
            cym[m] = py
            key[m] = row * 100 + col
    du, dv = U - cxm, V - cym
    dhex = np.maximum(np.abs(du), np.abs(du * 0.5 + dv * 0.866))
    dhex = np.maximum(dhex, np.abs(du * 0.5 - dv * 0.866))
    wall_w = max(1.0, 1.0 / pt.k) * 1.05
    cell = fm & P.erode(fm, 1) & (dhex < r * 0.866 - wall_w)
    rngc = random.Random(17)
    caps = {k_ for k_ in np.unique(key[cell]) if rngc.random() < 0.16}
    capm = cell & np.isin(key, list(caps))
    hon = cell & ~capm
    depth = np.clip(dv / r, -1, 1)
    hv = 0.62 + 0.3 * depth
    rgb, _ = P.quant(np.clip(hv, 0, 0.999), 'honey', 2, 5)
    P.put(a, hon, rgb)
    P.put(a, hon & ~P.shift(hon, 1, 1), P.C('honey', 1))            # the far wall's shadow
    glint = hon & (np.abs(du + r * 0.22) < 0.55 / pt.k) & (np.abs(dv - r * 0.3) < 0.55 / pt.k)
    P.put(a, glint, P.C('honey', 6))
    P.put(a, capm, P.C('comb', 3))
    P.put(a, capm & ~P.shift(capm, -1, -1), P.C('comb', 2))
    P.put(a, capm & ~P.shift(capm, 1, 1), P.C('comb', 4))
    P.inner_outline(a, fm, 1, -1)
    P.inner_outline(a, side | fm, 1, 0)
    # honey welling over the front edge of the cut side in two places
    for (dx, ln) in ((40, 7), (92, 9)):
        x0, _ = pt.p(dx, 0)
        col = side[:, int(min(W - 1, x0))]
        ys = np.nonzero(col)[0]
        if len(ys) == 0:
            continue
        y0 = (ys.min() - pt.oy) / pt.k
        tube(pt, [(dx, y0), (dx + 0.4, y0 + ln * 0.6), (dx, y0 + ln)], 2.6, 2.0, 'honey', 2, 5, spec=True, dark=1)
    # ---- the dipper: a turned wooden handle and a grooved head, coated
    handle = [(148, 70), (126, 92), (104, 112)]
    tube(pt, P.bez(*handle, n=30), 2.4, 2.8, 'hinoki', 1, 5, dark=1)
    knob = sphere(pt, 146, 72, 4.0, 4.0, 'hinoki', 1, 5, spec=0.3)
    # the head: a short fat spindle, lying along the handle's line
    hx0, hy0 = 92, 124
    ang = math.atan2(handle[2][1] - handle[0][1], handle[2][0] - handle[0][0])
    cx, cy = pt.p(hx0, hy0)
    hl, hr = pt.l(17), pt.l(9.5)
    u = ((X - cx) * math.cos(ang) + (Y - cy) * math.sin(ang)) / hl
    v = (-(X - cx) * math.sin(ang) + (Y - cy) * math.cos(ang)) / hr
    prof = 0.72 + 0.28 * np.cos(u * math.pi * 0.5)
    head = (np.abs(u) < 1) & (np.abs(v) < prof)
    nzz = np.sqrt(np.clip(1 - (v / np.maximum(prof, 0.1)) ** 2, 0, 1))
    nx = -math.sin(ang) * v / np.maximum(prof, 0.1)
    ny = math.cos(ang) * v / np.maximum(prof, 0.1)
    lv = np.clip(nx * P.LIGHT[0] + ny * P.LIGHT[1] + nzz * P.LIGHT[2], 0, 1)
    groove = (np.abs(((u + 1) * 4.5) % 1.0 - 0.5) < 0.16) & (np.abs(u) < 0.85)
    lvv = np.where(groove, lv * 0.45, lv)
    rgb, _ = P.quant(np.clip(0.1 + 0.9 * lvv, 0, 0.999), 'honey', 1, 5)
    P.put(a, head, rgb)
    P.put(a, head & groove & (lv > 0.6), P.C('honey', 2))
    P.put(a, head & ~groove & (lv > 0.93), P.C('honey', 6))
    P.inner_outline(a, head, 1, 0)
    # a thread of honey falling from the head and a small pool on the paper under it
    tube(pt, [(84, 134), (83.5, 139), (83, 143)], 1.3, 1.1, 'honey', 2, 5, dark=1)
    pool = P.ellipse(W, H, *pt.p(82, 145.5), pt.l(9), pt.l(3.0, 1.0)) & (a[..., 3] == 0)
    P.put(a, pool, P.C('honey', 3))
    P.put(a, pool & (P.edge_dir(pool, 0, -1)), P.C('honey', 5))
    P.inner_outline(a, pool, 1, 0)
