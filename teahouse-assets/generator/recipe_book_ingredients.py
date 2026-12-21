"""Hand-painted ingredient plates for the tea master's ledger.

Every ingredient is a small still life composed in a 150x150 "plate" frame: the naturalist's plate on the
detail page, repainted natively (no resampling) for the specimen card in the index grid, and boxed down
from the plate for the thumbnails, so every size shows the same composition. Each plate is painted at the
scale that gives all specimens the same visual weight, centred, with one shared contact shadow. Forms are masks
with height fields lit from the upper left and snapped to hue-shifted ramps; every part gets its own
inner outline, the whole sprite a selective outline (ash_palette.selout), stray pixels are despeckled.
"""
import math
import random

import numpy as np

import recipe_book_paint as P

SIZES = {'plate': (150, 150), 'card': (84, 78), 'thumb': (30, 30)}


class Pt:
    """Maps plate coordinates (0..150) onto the target canvas for one size."""

    def __init__(self, mode, crop, seed, margin=1):
        W, H = SIZES[mode]
        self.W, self.H, self.mode = W, H, mode
        x0, y0, x1, y1 = crop
        self.k = min((W - 2 * margin) / (x1 - x0), (H - 2 * margin) / (y1 - y0))
        self.ox = (W - (x1 - x0) * self.k) / 2 - x0 * self.k
        self.oy = (H - (y1 - y0) * self.k) / 2 - y0 * self.k
        self.a = P.canvas(W, H)
        self.rng = random.Random(seed)
        self.big = self.k > 0.8
        self.small = self.k < 0.3
        # which drawn form each pixel belongs to (a leaf, a berry, a stem): filled in by the primitives,
        # so the pen can outline every form on its own (recipe_book_hand.inkwash)
        self.rec = np.zeros((H, W), np.int32)
        self.rec_n = 0

    def p(self, x, y):
        return (self.ox + x * self.k, self.oy + y * self.k)

    def ps(self, pts):
        return [self.p(x, y) for x, y in pts]

    def l(self, d, mn=0.0):
        return max(mn, d * self.k)


# ======================================================================================= primitives
def _midrib(pt, base, tip, bend, n=140):
    b = np.array(pt.p(*base))
    t_ = np.array(pt.p(*tip))
    d = t_ - b
    L = np.linalg.norm(d) + 1e-6
    perp = np.array([-d[1], d[0]]) / L
    c = (b + t_) / 2 + perp * bend * L
    pts = P.bez(b, c, t_, n=n)
    return pts, L


def leaf(pt, base, tip, width, ramp, lo=1, hi=None, bend=0.12, serr=0.0, nserr=14, veins=True,
         fold=0.6, gloss=0.0, edge_ramp=None, edge_w=0.0, pucker=0.0, shape=0.75, tipcurl=0.0,
         dark=2, blade=None, curl_under=0.0, vein_dark=False, wilt=0.0, vein_n=None):
    """A leaf from base to tip (plate coords). width = half width at its widest (plate px).
    Returns its mask."""
    a, rng = pt.a, pt.rng
    H, W = a.shape[:2]
    cols = P.R(ramp)
    hi = len(cols) - 1 if hi is None else hi
    pts, L = _midrib(pt, base, tip, bend)
    n = len(pts)
    t = np.linspace(0, 1, n)
    wpx = pt.l(width, 0.8)
    prof = np.sin(np.pi * np.clip(t, 0, 1) ** shape) ** 0.85 if blade is None else blade(t)
    wt = wpx * prof
    x0 = int(max(0, pts[:, 0].min() - wpx - 2))
    x1 = int(min(W, pts[:, 0].max() + wpx + 3))
    y0 = int(max(0, pts[:, 1].min() - wpx - 2))
    y1 = int(min(H, pts[:, 1].max() + wpx + 3))
    if x1 <= x0 or y1 <= y0:
        return np.zeros((H, W), bool)
    X, Y = P.grid(x1 - x0, y1 - y0)
    X += x0
    Y += y0
    dx = X[..., None] - pts[None, None, :, 0]
    dy = Y[..., None] - pts[None, None, :, 1]
    d2 = dx * dx + dy * dy
    i = np.argmin(d2, axis=2)
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(1e-6, np.linalg.norm(tang, axis=1, keepdims=True))
    ddx = np.take_along_axis(dx, i[..., None], 2)[..., 0]
    ddy = np.take_along_axis(dy, i[..., None], 2)[..., 0]
    s = ddx * (-tang[i, 1]) + ddy * tang[i, 0]
    along = ddx * tang[i, 0] + ddy * tang[i, 1]
    tt = t[i]
    w = wt[i]
    if serr:
        saw = (tt * nserr) % 1.0
        w = w * (1 - serr * (1 - saw) * (tt > 0.08) * (tt < 0.96))
    if wilt:
        w = w * (1 - wilt * (0.5 + 0.5 * np.sin(tt * 9 + np.sign(s) * 2)) * (np.abs(s) > 0))
    inside = (np.abs(s) <= w) & (np.abs(along) < 1.2) & (w > 0.3)
    # the blade's surface: convex across, sunk along the midrib, quilted between veins if puckered
    r = np.clip(np.abs(s) / np.maximum(w, 0.5), 0, 1)
    hgt = np.sqrt(np.clip(1 - r ** 2, 0, 1)) * wpx * 0.55
    hgt -= np.exp(-(s / 0.9) ** 2) * fold * 1.2
    side = np.sign(s + 1e-6)
    # each half tilts away from the midrib (a shallow V)
    hgt += fold * np.abs(s) * 0.25
    if pucker and wpx > 4:
        vk = (tt * 9 - r * 1.4) % 1.0
        hgt += pucker * np.sin(vk * np.pi) * (r < 0.9) * wpx * 0.08
    gy, gx = np.gradient(hgt)
    nrm = np.dstack([-gx, -gy, np.ones_like(hgt)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    lv = np.clip(nrm @ P.LIGHT, 0, 1)
    v = 0.1 + 0.95 * lv
    # base darker (in the shade of the stem), tip catches light; curl-under edge darker
    v -= 0.12 * (1 - tt) ** 3
    if curl_under:
        v -= curl_under * (r > 0.8)
    rgb, idx = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi)
    sub = a[y0:y1, x0:x1]
    sub[inside, :3] = rgb[inside]
    sub[inside, 3] = 255
    # margin tint (oolong's red edge, autumn)
    if edge_ramp and edge_w:
        em = inside & (r > 1 - edge_w)
        er, _ = P.quant(np.clip(v, 0, 0.999), edge_ramp, 1, len(P.R(edge_ramp)) - 2)
        sub[em, :3] = er[em]
    full = np.zeros((H, W), bool)
    full[y0:y1, x0:x1] = inside
    # veins
    if veins and wpx >= 3.2:
        mid = inside & (np.abs(s) < (0.75 if wpx > 6 else 0.55)) & (tt < 0.94) & (tt > 0.02)
        nv = max(3, int(L / 9)) if vein_n is None else vein_n
        sec = np.zeros_like(inside)
        for kk in range(1, nv):
            tk = kk / nv * 0.88
            sec |= inside & (np.abs((tt - tk) * L - r * wpx * 0.9) < 0.55) & (r > 0.12) & (r < 0.86)
        if wpx >= 5:
            vm = np.zeros((H, W), bool)
            vm[y0:y1, x0:x1] = sec
            if vein_dark:
                P.shift_ramp(a, vm, -1)
            else:
                P.shift_ramp(a, vm & np.pad(side > 0, ((y0, H - y1), (x0, W - x1))), 1)
                P.shift_ramp(a, vm & np.pad(side <= 0, ((y0, H - y1), (x0, W - x1))), -1)
        mm = np.zeros((H, W), bool)
        mm[y0:y1, x0:x1] = mid
        P.shift_ramp(a, mm, 1 if not vein_dark else 2)
    if gloss and wpx > 3:
        hv = P.LIGHT + np.array([0, 0, 1.0])
        hv /= np.linalg.norm(hv)
        sp = np.clip(nrm @ hv, 0, 1) ** 22
        gm = np.zeros((H, W), bool)
        gm[y0:y1, x0:x1] = inside & (sp > 1 - gloss)
        P.put(a, gm, tuple(cols[min(hi + 1, len(cols) - 1)]))
    P.inner_outline(a, full, dark, 0)
    return full


def tube(pt, pts, r0, r1, ramp, lo=1, hi=None, rings=0, ring_dark=1, dark=1, spec=False):
    """A shaded round stem / twig / root along plate-coordinate points."""
    a = pt.a
    H, W = a.shape[:2]
    pp = np.array(pt.ps(pts))
    m, ac, al = P.tube(W, H, pp, pt.l(r0, 0.5), pt.l(r1, 0.45))
    if not m.any():
        return m
    nz = np.sqrt(np.clip(1 - ac ** 2, 0, 1))
    tangs = np.gradient(P.resample(pp, 0.35), axis=0)
    # the across direction in screen space: perpendicular of the local tangent
    gy, gx = np.gradient(ac)
    gl = np.maximum(1e-6, np.hypot(gx, gy))
    nx, ny = gx / gl * ac, gy / gl * ac
    v = 0.12 + 0.9 * np.clip(nx * P.LIGHT[0] + ny * P.LIGHT[1] + nz * P.LIGHT[2], 0, 1)
    cols = P.R(ramp)
    hi = len(cols) - 1 if hi is None else hi
    rgb, _ = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi)
    P.put(a, m, rgb)
    if spec:
        P.put(a, m & (v > 0.97), tuple(cols[min(len(cols) - 1, hi + 1)]))
    if rings:
        L = np.sum(np.linalg.norm(np.diff(pp, axis=0), axis=1))
        rm = m & (((al * L / max(1, pt.l(rings, 1))) % 1.0) < (0.8 / max(1, pt.l(rings, 1)))) & (np.abs(ac) < 0.85)
        P.shift_ramp(a, rm, -ring_dark)
    P.inner_outline(a, m, dark, 0)
    return m


def sphere(pt, cx, cy, rx, ry, ramp, lo=1, hi=None, rot=0.0, spec=0.6, spec_ramp=None, flat=1.0,
           dark=2, light=None):
    a = pt.a
    H, W = a.shape[:2]
    x, y = pt.p(cx, cy)
    rxp, ryp = pt.l(rx, 0.7), pt.l(ry, 0.7)
    m = P.ellipse(W, H, x, y, rxp, ryp, rot)
    if not m.any():
        return m
    X, Y = P.grid(W, H)
    c, s = math.cos(rot), math.sin(rot)
    u = ((X - x) * c + (Y - y) * s) / rxp
    vv = (-(X - x) * s + (Y - y) * c) / ryp
    nz = np.sqrt(np.clip(1 - u * u - vv * vv, 0, 1)) * flat
    nx = u * c - vv * s
    ny = u * s + vv * c
    nrm = np.dstack([nx, ny, nz])
    nrm /= np.maximum(1e-6, np.linalg.norm(nrm, axis=2, keepdims=True))
    L = P.LIGHT if light is None else light
    lv = np.clip(nrm @ L, 0, 1)
    v = 0.08 + 0.95 * lv
    # bounce light from the paper under the bottom-right rim
    v += 0.10 * np.clip(nx * 0.6 + ny * 0.8, 0, 1) ** 3
    cols = P.R(ramp)
    hi = len(cols) - 1 if hi is None else hi
    rgb, _ = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi)
    P.put(a, m, rgb)
    if spec:
        hv = L + np.array([0, 0, 1.0])
        hv /= np.linalg.norm(hv)
        sp = np.clip(nrm @ hv, 0, 1) ** 40
        sc = tuple(P.R(spec_ramp)[-1]) if spec_ramp else tuple(cols[-1])
        P.put(a, m & (sp > 1 - spec * 0.5), sc)
    P.inner_outline(a, m, dark, 0)
    return m


def blob(pt, poly_pts, ramp, lo=1, hi=None, R=None, dark=2, profile='round', noise=0.0, spec=0.0):
    """A soft-shaded irregular blob from a plate-coordinate polygon."""
    a = pt.a
    H, W = a.shape[:2]
    m = P.poly(W, H, pt.ps(poly_pts))
    if not m.any():
        return m
    hf = P.dome(m, R, profile)
    if noise:
        hf = hf + noise * P.vnoise(W, H, max(1.5, pt.l(4)), pt.rng, 1)
    v, sp = P.lit(hf, spec_pow=20)
    cols = P.R(ramp)
    hi = len(cols) - 1 if hi is None else hi
    rgb, _ = P.quant(np.clip(0.05 + v * 0.95, 0, 0.999), ramp, lo, hi)
    P.put(a, m, rgb)
    if spec:
        P.put(a, m & (sp > 1 - spec), tuple(cols[min(len(cols) - 1, hi + 1)]))
    P.inner_outline(a, m, dark, 0)
    return m


def scatter_px(pt, region, n, cols, rng=None):
    rng = rng or pt.rng
    a = pt.a
    H, W = a.shape[:2]
    x0, y0, x1, y1 = region
    for _ in range(n):
        x, y = pt.p(rng.uniform(x0, x1), rng.uniform(y0, y1))
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H:
            a[y, x, :3] = rng.choice(cols)
            a[y, x, 3] = 255


def ellipse_poly(cx, cy, rx, ry, n=24, wob=0.0, rng=None, rot=0.0):
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        r = 1 + (wob * rng.uniform(-1, 1) if rng else 0)
        x, y = math.cos(th) * rx * r, math.sin(th) * ry * r
        c, s = math.cos(rot), math.sin(rot)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


# ======================================================================================= ingredients


def heap(pt, cx, base_y, R, H0, ramp, lo, hi, phi=0.62, bumps=(), grain=0.0, seed=3):
    """A heap of powder as a real surface of revolution, ray-marched from the brewer's eye
    (looking down at ~35 degrees). Returns its mask."""
    a = pt.a
    Hh, W = a.shape[:2]
    X, Y = P.grid(W, Hh)
    sx0, sy0 = pt.p(cx, base_y)
    Rp, Hp = pt.l(R), pt.l(H0)
    c, s = math.cos(phi), math.sin(phi)
    rng = random.Random(seed)

    def h(xw, zw):
        r = np.hypot(xw, zw) / Rp
        base = Hp * np.clip(1 - r ** 1.7, 0, None) ** 1.25
        for (bx, bz, br, bh) in bumps:
            base = base + pt.l(bh) * np.exp(-(((xw - pt.l(bx)) ** 2 + (zw - pt.l(bz)) ** 2) / pt.l(br) ** 2)) * (r < 1)
        return base
    hit = np.zeros((Hh, W), bool)
    hz = np.zeros((Hh, W))
    xw = X - sx0
    for k in range(160):
        yv = Hp * 1.3 * (1 - k / 159)
        zw = (Y - sy0 + yv * c) / s
        hh = h(xw, zw)
        new = ~hit & (yv <= hh)
        hz[new] = zw[new]
        hit |= new
    hit &= (np.hypot(xw, hz) < Rp * 1.0)
    e = 0.6
    gx = (h(xw + e, hz) - h(xw - e, hz)) / (2 * e)
    gz = (h(xw, hz + e) - h(xw, hz - e)) / (2 * e)
    n = np.dstack([-gx, np.ones_like(gx), -gz])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.55, 0.75, 0.38])
    L /= np.linalg.norm(L)
    v = 0.02 + 1.0 * np.clip(n @ L, 0, 1) ** 1.3
    # contact shadow where the heap meets the paper
    v -= 0.25 * np.exp(-np.clip((sy0 + pt.l(4) - Y) / max(1.0, pt.l(5)), 0, None)) * (Y > sy0 - pt.l(14))
    if grain:
        v += grain * P.vnoise(W, Hh, max(1.1, pt.l(1.6)), rng, 1)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi)
    P.put(a, hit, rgb)
    return hit


def jade_oolong(pt):
    rng = pt.rng
    # the unfurled leaf: green with the oxidised red rim, crinkled from rolling
    leaf(pt, (26, 98), (132, 26), 23, 'oolong', 1, 6, bend=0.12, serr=0.07, nserr=22, edge_ramp='rubric',
         edge_w=0.1, pucker=0.9, gloss=0.18, fold=0.7)
    tube(pt, [(10, 112), (20, 104), (27, 98)], 1.8, 1.4, 'oolong', 2, 5)
    # rolled pearls
    pearls = [(46, 124, 10), (66, 132, 9), (84, 122, 10.5), (104, 132, 9), (122, 120, 8.5), (60, 112, 8),
              (94, 108, 7.5), (30, 136, 7.5), (136, 136, 7)]
    if pt.mode == 'thumb':
        pearls = [(66, 120, 12), (90, 116, 11), (78, 132, 10)]
    for (x, y, r) in sorted(pearls, key=lambda q: q[1]):
        m = sphere(pt, x, y, r, r * 0.86, 'oolong', 0, 5, rot=rng.uniform(0, 3), spec=0.3)
        # the rolled leaf's edges wrapping round the ball
        a = pt.a
        H, W = a.shape[:2]
        X, Y = P.grid(W, H)
        cx, cy = pt.p(x, y)
        rp = pt.l(r)
        if rp > 3:
            for k in range(3):
                ang = rng.uniform(0, math.pi)
                off = rng.uniform(-0.45, 0.45) * rp
                d = (X - cx) * math.cos(ang) + (Y - cy) * math.sin(ang) - off
                curv = ((X - cx) * -math.sin(ang) + (Y - cy) * math.cos(ang)) ** 2 / (rp * 3)
                ln = m & (np.abs(d - curv) < 0.55)
                P.shift_ramp(a, ln, -2)
                P.shift_ramp(a, P.shift(ln, -1, -1) & m & ~ln, 1)
            # a stem nub
            sx, sy = cx + rp * 0.55, cy - rp * 0.7
            if 0 <= int(sy) < H and 0 <= int(sx) < W:
                a[int(sy), int(sx), :3] = P.C('roast', 4)
                a[int(sy), int(sx), 3] = 255


def tea_brick(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    # a pressed brick in three-quarter view: top face, front face, right face, one corner broken off
    top = [(22, 62), (108, 44), (140, 66), (56, 88)]
    front = [(22, 62), (56, 88), (56, 118), (22, 92)]
    right = [(56, 88), (140, 66), (140, 96), (56, 118)]
    faces = []
    for pts, lo, hi in ((front, 1, 4), (right, 0, 3), (top, 2, 6)):
        m = P.poly(W, H, pt.ps(pts))
        v = 0.5 + 0.12 * P.vnoise(W, H, max(1.5, pt.l(3)), rng, 2)
        rgb, _ = P.quant(np.clip(v, 0, 0.999), 'brick', lo, hi)
        P.put(a, m, rgb)
        faces.append(m)
    # compressed leaf flakes on every face
    for _ in range(int(160 * pt.k)):
        x, y = rng.uniform(20, 140), rng.uniform(44, 118)
        xx, yy = pt.p(x, y)
        L = max(1, int(pt.l(rng.uniform(2, 5))))
        ang = rng.uniform(0, math.pi)
        for t in range(L):
            px, py = int(xx + math.cos(ang) * t), int(yy + math.sin(ang) * t)
            if 0 <= px < W and 0 <= py < H and P.alpha(a)[py, px]:
                a[py, px, :3] = P.step_rgb(tuple(a[py, px, :3]), rng.choice((-1, -1, 1)))
    # stamped seal on the top face
    cx, cy = pt.p(80, 66)
    X, Y = P.grid(W, H)
    rr = pt.l(13)
    d = np.hypot((X - cx), (Y - cy) * 1.9)
    ring = faces[2] & (np.abs(d - rr) < 0.7)
    P.shift_ramp(a, ring, -2)
    P.shift_ramp(a, P.shift(ring, 1, 1) & faces[2] & ~ring, 1)
    # edges
    for m in faces:
        P.inner_outline(a, m, 1, 0)


def osmanthus(pt):
    rng = pt.rng
    twig = P.bez((14, 146), (40, 104), (70, 66), (124, 20), n=60)
    leaves = [((40, 108), (6, 72), 11), ((44, 102), (86, 128), 12), ((70, 68), (30, 36), 11),
              ((72, 64), (120, 82), 11.5), ((104, 34), (140, 46), 8)]
    for base, tip, w in leaves:
        leaf(pt, base, tip, w, 'oolong', 0, 4, bend=0.08, serr=0.08, nserr=18, gloss=0.35, fold=0.4)
    tube(pt, twig, 2.4, 1.2, 'twig', 1, 4, rings=0)
    # blossom clusters at the leaf axils
    clusters = [(46, 100, 10), (76, 64, 9), (100, 40, 7), (60, 84, 5)]
    if pt.mode == 'thumb':
        clusters = [(46, 100, 9), (76, 64, 8)]
    for (cx, cy, n) in clusters:
        fl = []
        for _ in range(400):
            if len(fl) >= min(n, 6):
                break
            ang = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0, 9)
            q = (cy + math.sin(ang) * r * 0.8, cx + math.cos(ang) * r)
            if all((q[0] - o[0]) ** 2 + (q[1] - o[1]) ** 2 > 6.2 ** 2 for o in fl):
                fl.append(q)
        fl.sort()
        for y, x in fl:
            blossom4(pt, x, y, 5.2, 'osman', rng)


def blossom4(pt, x, y, r, ramp, rng, dried=False):
    """A tiny four-petalled osmanthus flower, seen at an angle."""
    a = pt.a
    H, W = a.shape[:2]
    cx, cy = pt.p(x, y)
    rp = pt.l(r, 1.2)
    rot = rng.uniform(0, math.pi / 2)
    X, Y = P.grid(W, H)
    m = np.zeros((H, W), bool)
    for k in range(4):
        ang = rot + k * math.pi / 2
        px, py = cx + math.cos(ang) * rp * 0.55, cy + math.sin(ang) * rp * 0.45
        m |= np.hypot((X - px) / 1.0, (Y - py) / 0.9) < rp * 0.42
    if not m.any():
        return
    # flat petals: a lit upper-left half and a shaded lower-right half, a dark eye
    P.shift_ramp(a, P.shift(m, 1, 1) & ~m & (a[..., 3] == 255), -1)
    P.put(a, m, P.C(ramp, 3))
    P.put(a, m & ((X - cx) + (Y - cy) < -rp * 0.15), P.C(ramp, 4))
    P.put(a, m & ((X - cx) + (Y - cy) > rp * 0.45), P.C(ramp, 2))
    centre = np.hypot(X - cx, Y - cy) < max(0.7, rp * 0.2)
    P.put(a, centre, P.C('osman', 0))
    P.inner_outline(a, m, 1, 0)


def goji(pt):
    rng = pt.rng
    twig = P.bez((6, 40), (50, 20), (100, 30), (146, 64), n=60)
    tube(pt, twig, 1.8, 1.1, 'twig', 1, 4)
    # narrow grey-green leaves, alternate
    for k, t in enumerate(np.linspace(0.1, 0.9, 7)):
        i = int(t * 59)
        bx, by = twig[i]
        side = 1 if k % 2 else -1
        ang = -0.6 * side + rng.uniform(-0.3, 0.3)
        ln = rng.uniform(24, 32)
        tip = (bx + math.cos(ang - 0.6) * ln * 0.8, by + math.sin(ang - 0.6) * ln * side * -1 - 10 * side)
        leaf(pt, (bx, by), tip, 5.2, 'basil', 1, 5, bend=0.14 * side, veins=True, fold=0.6, shape=0.9, gloss=0.2)
    # hanging berries
    berries = [(30, 34, 0.2), (56, 30, -0.1), (80, 30, 0.15), (104, 38, -0.2), (126, 50, 0.1)]
    for (bx, by, sw) in berries:
        L = rng.uniform(10, 16)
        ex, ey = bx + sw * L, by + L
        tube(pt, [(bx, by), (ex, ey)], 0.6, 0.5, 'basil', 1, 3, dark=0)
        # calyx
        sphere(pt, ex, ey + 1.5, 2.2, 1.6, 'basil', 1, 4, spec=0)
        sphere(pt, ex + sw * 9, ey + 11, 5.4, 10, 'goji', 1, 5, rot=-sw * 0.8, spec=0.6, spec_ramp='goji')
    # dried berries at the foot
    if pt.mode == 'plate':
        for (x, y, r) in ((36, 128, 0.4), (58, 136, -0.6), (84, 126, 1.0), (108, 138, 0.2), (126, 124, -1.2)):
            m = sphere(pt, x, y, 4, 8, 'goji', 0, 4, rot=r, spec=0.25, flat=0.6)
            a = pt.a
            H, W = a.shape[:2]
            X, Y = P.grid(W, H)
            cx, cy = pt.p(x, y)
            for k in (-1, 1):
                cr = m & (np.abs((X - cx) * math.cos(r) + (Y - cy) * math.sin(r) - k * pt.l(1.6)) < 0.5)
                P.shift_ramp(a, cr, -2)


def mistberry(pt):
    rng = pt.rng
    a = pt.a
    stem = P.bez((60, 4), (64, 30), (70, 50), (72, 66), n=30)
    leaf(pt, (66, 26), (20, 14), 9, 'ashleaf', 1, 5, bend=0.2, serr=0.1, nserr=10)
    leaf(pt, (68, 36), (118, 22), 9.5, 'ashleaf', 1, 5, bend=-0.16, serr=0.1, nserr=10)
    tube(pt, stem, 1.4, 1.1, 'ash', 2, 6)
    berries = [(72, 76, 9), (58, 86, 9.5), (86, 88, 10), (71, 99, 10.5), (52, 106, 9), (90, 108, 9.5),
               (72, 120, 10), (57, 126, 8.5), (88, 126, 8.5), (102, 96, 7.5), (42, 94, 7)]
    if pt.mode == 'thumb':
        berries = [(60, 90, 13), (88, 94, 13), (72, 116, 14)]
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    for (x, y, r) in berries:
        sx, sy = stem[-1]
        tube(pt, [(sx, sy), ((sx + x) / 2, (sy + y) / 2 - 3), (x, y - r * 0.7)], 0.55, 0.5, 'ash', 2, 5, dark=0)
    for (x, y, r) in sorted(berries, key=lambda b: b[1]):
        m = sphere(pt, x, y, r, r * 0.95, 'mistberry', 0, 4, spec=0.25, spec_ramp='mist')
        cx, cy = pt.p(x, y)
        rp = pt.l(r)
        # the bloom: a dusty pale veil on the upper half, broken
        bl = m & ((Y - cy) < rp * 0.35) & (P.vnoise(W, H, max(1.2, rp * 0.3), rng, 1) > -0.25)
        yy, xx = np.mgrid[0:H, 0:W]
        P.put(a, bl & ((xx + yy) % 2 == 0), P.C('mist', 2))
        P.put(a, bl & ((xx + yy) % 2 == 0) & ((Y - cy) < -rp * 0.3) & ((X - cx) < 0), P.C('mist', 4))
        # the crown at the blossom end (a little five-point star scar)
        if rp > 3.5:
            ccx, ccy = cx + rp * 0.25, cy + rp * 0.35
            crown = (np.hypot(X - ccx, Y - ccy) < rp * 0.28)
            P.put(a, crown & m, P.C('mistberry', 0))
            P.put(a, crown & m & (np.hypot(X - ccx, Y - ccy) < rp * 0.12), P.C('mistberry', 2))


def _bilerp(q, u, v):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = q
    top = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
    bot = (x3 + (x2 - x3) * u, y3 + (y2 - y3) * u)
    return (top[0] + (bot[0] - top[0]) * v, top[1] + (bot[1] - top[1]) * v)


def mint(pt):
    rng = pt.rng
    # square stem, opposite pairs well apart, a tight crown of young leaves on top
    stem = P.bez((70, 148), (66, 116), (78, 74), (74, 34), n=50)
    m = tube(pt, stem, 2.2, 1.6, 'mint', 1, 4)
    a = pt.a
    if pt.k > 0.4:
        P.shift_ramp(a, m & P.shift(m, -1, 0) & ~P.shift(m, -2, 0), 1)
    pairs = [(0.42, 44, 15, 0.15), (0.78, 32, 11.5, 0.45)]
    for j, (t, ln, w, up) in enumerate(pairs):
        i = int(t * 49)
        bx, by = stem[i]
        for side in (-1, 1):
            dirx, diry = side * math.cos(0.55 + up * 0.4), -math.sin(0.55 + up * 0.4)
            b0 = (bx + dirx * 6, by + diry * 6)
            tube(pt, [(bx, by), b0], 1.2, 1.0, 'mint', 1, 4, dark=1)
            tip = (b0[0] + dirx * ln, b0[1] + diry * ln + 4)
            leaf(pt, b0, tip, w, 'mint', 1, 6, bend=0.16 * side, serr=0.16, nserr=12, pucker=1.0,
                 shape=0.62, vein_dark=True, fold=0.9, gloss=0.06, vein_n=5)
    # crown: small leaves folded upward round the bud
    tx, ty = stem[-1]
    for (dx, dy, w) in ((-14, -14, 5.5), (14, -15, 5.5), (-5, -22, 4.5), (6, -23, 4.5)):
        leaf(pt, (tx, ty + 2), (tx + dx, ty + dy), w, 'mint', 2, 6, bend=0.25 * (1 if dx > 0 else -1),
             serr=0.12, nserr=8, pucker=0.6, shape=0.5, vein_dark=True, fold=1.0, vein_n=3)


def moon_jasmine(pt):
    rng = pt.rng
    vine = P.bez((10, 140), (40, 80), (100, 100), (140, 20), n=60)
    tube(pt, vine, 1.6, 1.0, 'basil', 1, 4)
    for t in (0.2, 0.45, 0.7):
        i = int(t * 59)
        bx, by = vine[i]
        leaf(pt, (bx, by), (bx - 24, by - 12), 7, 'basil', 1, 4, bend=0.15)
    for (x, y, r) in ((40, 70, 12), (86, 92, 13), (118, 48, 11), (64, 118, 9)):
        star5(pt, x, y, r, 'jasm', rng)


def star5(pt, x, y, r, ramp, rng):
    a = pt.a
    H, W = a.shape[:2]
    cx, cy = pt.p(x, y)
    rp = pt.l(r, 2)
    X, Y = P.grid(W, H)
    th = np.arctan2(Y - cy, X - cx)
    d = np.hypot(X - cx, Y - cy)
    rr = rp * (0.45 + 0.55 * np.abs(np.cos(th * 2.5 + rng.uniform(0, 1)))) ** 0.6
    m = d < rr
    hf = P.dome(m, None) - np.where(d < rp * 0.25, 1, 0)
    v = P.lit(hf, amb=0.3)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), ramp, 1, 4)
    P.put(a, m, rgb)
    P.put(a, d < max(0.7, rp * 0.14), P.C('osman', 3))
    P.inner_outline(a, m, 1, 0)


def silence_root(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    # fine rootlets first (behind)
    main = P.bez((60, 20), (66, 60), (82, 96), (104, 146), n=60)
    branches = [P.bez((70, 64), (50, 86), (36, 100), (22, 128), n=40),
                P.bez((80, 88), (104, 96), (122, 108), (138, 120), n=40),
                P.bez((66, 50), (44, 56), (30, 62), (14, 60), n=30)]
    if pt.mode != 'thumb':
        for br in [main] + branches:
            for _ in range(5):
                i = rng.randrange(8, len(br) - 2)
                px, py = br[i]
                ang = rng.uniform(0, 2 * math.pi)
                ln = rng.uniform(6, 14)
                pts = [(px + math.cos(ang) * t + math.sin(t * 0.7) * 1.2, py + math.sin(ang) * t) for t in np.linspace(0, ln, 8)]
                P.polyline_px(a, pt.ps(pts), P.C('silroot', 2))
    for br in branches:
        mm = tube(pt, br, 3.4, 0.9, 'silroot', 1, 5)
        wrinkles(pt, mm, rng)
    mm = tube(pt, main, 7.8, 1.4, 'silroot', 1, 5)
    wrinkles(pt, mm, rng)
    # the cut crown, showing pale rings
    cx, cy = pt.p(59, 19)
    rx, ry = pt.l(8.2, 1.5), pt.l(4.4, 1)
    cut = P.ellipse(W, H, cx, cy, rx, ry, -0.1)
    P.put(a, cut, P.C('silroot', 4))
    X, Y = P.grid(W, H)
    rr = np.hypot((X - cx) / rx, (Y - cy) / ry)
    P.put(a, cut & (np.abs(rr - 0.6) < 0.12), P.C('silroot', 3))
    P.put(a, cut & (rr < 0.22), P.C('silroot', 2))
    P.put(a, cut & (rr > 0.86), P.C('silroot', 5))
    P.inner_outline(a, cut, 2, 0)
    # twine tied round the neck with a hanging loop (it dries on the beam)
    if pt.mode != 'thumb':
        for k in range(3):
            y = 27 + k * 2.4
            P.polyline_px(a, pt.ps([(52, y), (60, y + 1.5), (69, y + 0.5)]), P.C('linen', 2 + (k % 2)))
        loop = P.bez((66, 28), (86, 18), (90, 2), (74, 0), n=24)
        P.polyline_px(a, pt.ps(loop), P.C('linen', 2))
        P.polyline_px(a, pt.ps([(68, 31), (73, 38), (71, 44)]), P.C('linen', 3))


def wrinkles(pt, m, rng):
    """Irregular dry-root wrinkles: short curved dark nicks with a lit lip, a few long furrows."""
    a = pt.a
    H, W = a.shape[:2]
    ys, xs = np.nonzero(P.erode(m, 1))
    if len(xs) == 0:
        return
    for _ in range(max(3, len(xs) // 26)):
        i = rng.randrange(len(xs))
        x, y = xs[i], ys[i]
        ang = rng.uniform(-0.6, 0.6) + (1.2 if rng.random() < 0.5 else 0)
        ln = rng.randint(2, 4)
        for t in range(ln):
            xx, yy = int(x + math.cos(ang) * t), int(y + math.sin(ang) * t)
            if 0 <= xx < W and 0 <= yy < H and m[yy, xx]:
                a[yy, xx, :3] = P.step_rgb(tuple(a[yy, xx, :3]), -1)
                if 0 <= yy - 1 and m[yy - 1, xx]:
                    a[yy - 1, xx, :3] = P.step_rgb(tuple(a[yy - 1, xx, :3]), 1)


def ghostgill(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    shrooms = [(52, 58, 30, 1.0), (104, 82, 22, 0.8), (78, 104, 14, 0.6)]
    if pt.mode == 'thumb':
        shrooms = [(70, 60, 34, 1.0)]
    for (x, y, r, s) in shrooms:
        foot = 140 if pt.mode != 'thumb' else 140
        stem_pts = P.bez((x + 2, y), (x - 4 * s, (y + foot) / 2), (x + 4 * s, foot - 10), (x + 1, foot), n=30)
        sm = tube(pt, stem_pts, 2.6 * s + 0.8, 3.4 * s + 0.8, 'ghost', 1, 5)
        # ring (annulus)
        rx, ry = pt.p(x, y + 12 * s)
        ring = sm & (np.abs(Y - ry) < max(0.6, pt.l(1.2)))
        P.shift_ramp(a, ring, -1)
        P.shift_ramp(a, P.shift(ring, 0, -1) & sm & ~ring, 1)
        # cap: a bell seen a little from below: the gill fan under a thin translucent dome
        cx, cy = pt.p(x, y)
        rp = pt.l(r)
        capm = P.ellipse(W, H, cx, cy - rp * 0.15, rp, rp * 0.62) & (Y < cy + rp * 0.08)
        hf = P.dome(capm, None)
        v = P.lit(hf, amb=0.3)
        rgb, _ = P.quant(np.clip(v, 0, 0.999), 'ghost', 2, 5)
        P.put(a, capm, rgb)
        gills = P.ellipse(W, H, cx, cy + rp * 0.06, rp * 0.94, rp * 0.26) & ~(capm & (Y < cy - rp * 0.05))
        gills &= (Y >= cy - rp * 0.08)
        P.put(a, gills, P.C('ghost', 2))
        # gills fan out from the stem top: lines converge on (cx, cy + rp*0.1)
        th = np.arctan2((X - cx), (Y - cy + rp * 0.02) * 3.0 + 0.01)
        lines = gills & (np.sin(th * max(6, rp * 0.9)) > 0.35)
        P.put(a, lines, P.C('ghost', 1))
        P.put(a, gills & (np.abs(X - cx) < rp * 0.18) & (Y > cy), P.C('ghost', 0))
        # translucence: the cap's rim glows where light passes through it
        rim = capm & (np.hypot((X - cx) / rp, (Y - cy + rp * 0.15) / (rp * 0.62)) > 0.86)
        P.put(a, rim & (X < cx + rp * 0.4), P.C('ghost', 5))
        # faint gill lines seen through the thin cap
        P.inner_outline(a, capm | gills, 1, 0)


def ashpuff(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    balls = [(56, 104, 30, 25), (104, 116, 20, 16), (30, 128, 12, 10)]
    if pt.mode == 'thumb':
        balls = [(70, 100, 40, 32)]
    for (x, y, rx, ry) in balls:
        m = sphere(pt, x, y, rx, ry, 'ashsoil', 2, 6, spec=0, flat=0.8)
        cx, cy = pt.p(x, y)
        rxp, ryp = pt.l(rx), pt.l(ry)
        if rxp > 6:
            # cracked skin: a net of fine dark cracks with lit lips, larger plates on top
            pts = [(rng.uniform(cx - rxp, cx + rxp), rng.uniform(cy - ryp, cy + ryp)) for _ in range(int(rxp * 2.6))]
            d1 = np.full((H, W), 1e9)
            d2 = np.full((H, W), 1e9)
            for (px, py) in pts:
                d = np.hypot(X - px, (Y - py) * 1.2)
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = np.minimum(d1, d)
            top = (Y - cy) < ryp * 0.25
            crack = m & ((d2 - d1) < 0.7) & (np.hypot((X - cx) / rxp, (Y - cy) / ryp) < 0.9) & top
            P.shift_ramp(a, crack, -1)
            P.shift_ramp(a, P.shift(crack, 1, 1) & m & ~crack & top, 1)
            # warts: tiny lit bumps on the top
            wart = m & top & (P.vnoise(W, H, 1.3, rng, 1) > 0.7)
            P.shift_ramp(a, wart, 1)
            # the pore on top, sighing out dust
            px, py = cx + rxp * 0.1, cy - ryp * 0.78
            pore = np.hypot(X - px, (Y - py) * 1.6) < max(1, rxp * 0.12)
            P.put(a, pore & m, P.C('ashsoil', 0))


def ash_syrup(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    # a curl of silver ash bark behind
    if pt.mode == 'plate':
        leaf(pt, (110, 120), (146, 104), 8, 'ashleaf', 1, 5, bend=-0.2, serr=0.15, nserr=12)
        leaf(pt, (110, 120), (132, 146), 7, 'ashleaf', 1, 5, bend=0.2, serr=0.15, nserr=12)
        leaf(pt, (110, 120), (86, 142), 7.5, 'ashleaf', 1, 5, bend=0.15, serr=0.15, nserr=12)
        tube(pt, [(108, 122), (100, 130), (94, 138)], 1.2, 1.0, 'ash', 2, 5)
    # the carved ashwood spoon: long handle to the upper right, bowl lower left
    handle = P.bez((146, 20), (120, 42), (96, 62), (74, 80), n=50)
    hm = tube(pt, handle, 3.2, 4.0, 'hinoki', 0, 5, dark=1)
    # grain lines along the handle
    if pt.k > 0.4:
        gl = hm & (np.sin((X + Y * 1.1) / max(1, pt.l(2.2))) > 0.92)
        P.shift_ramp(a, gl, -1)
    cx, cy = pt.p(56, 94)
    rx, ry = pt.l(26), pt.l(19)
    bowl = P.ellipse(W, H, cx, cy, rx, ry, -0.55)
    hf = P.dome(bowl, None)
    v = P.lit(hf, amb=0.2)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'hinoki', 0, 5)
    P.put(a, bowl, rgb)
    grain = bowl & (np.sin((X * 0.8 + Y) / max(1, pt.l(2.6)) + np.hypot(X - cx, Y - cy) * 0.1) > 0.9)
    P.shift_ramp(a, grain, -1)
    P.inner_outline(a, bowl, 1, 0)
    # the syrup pool in the bowl: amber, darker deep, a violet glow at its heart, a sharp glint
    pool = P.ellipse(W, H, cx + pt.l(1), cy + pt.l(1), rx * 0.78, ry * 0.7, -0.55)
    d = np.hypot((X - cx) / (rx * 0.78), (Y - cy) / (ry * 0.7))
    pv = 0.75 - 0.5 * d + 0.25 * np.clip((Y - cy) / ry, -1, 1)
    prgb, _ = P.quant(np.clip(pv, 0, 0.999), 'lamp', 0, 4)
    P.put(a, pool, prgb)
    glow = pool & (np.hypot(X - cx - rx * 0.1, Y - cy - ry * 0.05) < max(1, rx * 0.22))
    yy, xx = np.mgrid[0:H, 0:W]
    P.put(a, glow, P.C('lamp', 4))
    P.put(a, glow & (np.hypot(X - cx - rx * 0.1, Y - cy - ry * 0.05) < max(0.7, rx * 0.11)), P.C('spirit', 4))
    P.put(a, pool & (np.hypot(X - cx + rx * 0.35, Y - cy + ry * 0.3) < max(0.8, rx * 0.12)), P.C('lamp', 5))
    P.shift_ramp(a, P.edge_of(pool) & ~P.edge_dir(pool, 0, -1), -1)
    # a slow drop leaving the bowl's lip
    dx, dy = 36, 112
    tube(pt, [(dx + 2, dy - 4), (dx, dy + 3), (dx - 0.5, dy + 10)], 2.2, 1.0, 'lamp', 1, 4, dark=1)
    sphere(pt, dx - 0.5, dy + 16, 3.4, 4.4, 'lamp', 1, 5, spec=0.8)


def lantern_cap(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    # a mossy chunk of ash log
    log = P.bez((16, 124), (52, 116), (96, 112), (134, 118), n=40)
    m = tube(pt, log, 15, 13, 'ashsoil', 1, 5, dark=1)
    fis = m & (np.sin((X * 0.18 + Y * 1.0) / max(1, pt.l(2.2)) + P.vnoise(W, H, max(2, pt.l(6)), rng, 1) * 2) > 0.75)
    P.shift_ramp(a, fis, -2)
    P.shift_ramp(a, P.shift(fis, 0, -1) & m & ~fis, 1)
    # the log's cut end
    ex, ey = pt.p(133, 118)
    end = P.ellipse(W, H, ex, ey, pt.l(5, 1), pt.l(13, 2))
    P.put(a, end, P.C('hinoki', 3))
    rr = np.hypot((X - ex) / pt.l(5, 1), (Y - ey) / pt.l(13, 2))
    P.put(a, end & (np.abs(rr - 0.55) < 0.12), P.C('hinoki', 2))
    P.inner_outline(a, end, 1, 0)
    caps = [(44, 74, 16), (78, 62, 20), (112, 80, 13), (64, 92, 9)]
    for (x, y, r) in caps:
        stem = [(x, y), (x + 1, y + 14), (x, 106)]
        tube(pt, stem, 2.2 * r / 16 + 0.6, 2.8 * r / 16 + 0.6, 'comb', 1, 4)
    for (x, y, r) in caps:
        cx, cy = pt.p(x, y)
        rp = pt.l(r)
        capm = P.ellipse(W, H, cx, cy, rp, rp * 0.62) & (Y < cy + rp * 0.18)
        # it glows from within: brightest at the heart, darker toward the rim
        d = np.hypot((X - cx) / rp, (Y - cy) / (rp * 0.62))
        v = 0.95 - 0.55 * d + 0.12 * P.lit(P.dome(capm, None))
        rgb, _ = P.quant(np.clip(v, 0, 0.999), 'lcap', 1, 5)
        P.put(a, capm, rgb)
        P.inner_outline(a, capm, 1, 0)
        under = P.ellipse(W, H, cx, cy + rp * 0.18, rp * 0.9, rp * 0.18) & ~capm
        P.put(a, under, P.C('lcap', 1))
        # spots
        for _ in range(3):
            sx, sy = cx + rng.uniform(-0.5, 0.5) * rp, cy + rng.uniform(-0.5, 0.0) * rp
            P.put(a, capm & (np.hypot(X - sx, Y - sy) < max(0.6, rp * 0.08)), P.C('lcap', 5))
    # glow: sparse warm pixels in the air round the caps


def heartbark(pt):
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    outer = [(14, 104), (60, 40), (136, 22), (142, 44), (78, 96), (24, 132)]
    m = blob(pt, outer, 'ash', 1, 6, R=pt.l(10), dark=1)
    inner = [(30, 108), (66, 56), (126, 36), (128, 46), (74, 92), (34, 122)]
    mi = P.poly(W, H, pt.ps(inner))
    v = 0.4 + 0.4 * np.sin((X - Y) / max(1, pt.l(3)))
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'spirit', 1, 4)
    P.put(a, mi, rgb)
    P.inner_outline(a, mi, 1, 0)
    gr = m & ~mi & (np.sin((X * 0.6 + Y) / max(1, pt.l(1.8))) > 0.85)
    P.shift_ramp(a, gr, -2)


def matcha(pt):
    """The ledger's original matcha study (restored): a lumpy heap of fine powder, ray-marched from the
    brewer's eye, with its grain, a dusting on the paper round its foot, a couple of tencha flakes and
    the bamboo scoop resting against it with its curled tip loaded."""
    rng = pt.rng
    a = pt.a
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    # two tencha flakes (the leaf matcha is milled from) beside the heap
    if pt.mode == 'plate':
        for (cx, cy, r) in ((24, 118, 6), (128, 122, 5)):
            pts = [(cx + math.cos(t) * r * rng.uniform(0.7, 1.15), cy + math.sin(t) * r * 0.55 * rng.uniform(0.7, 1.15))
                   for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
            blob(pt, pts, 'sencha', 2, 5, dark=1)
    # dust skirt on the paper first (under the heap): kept close to its foot
    if pt.mode != 'thumb':
        for _ in range(int(70 * pt.k)):
            ang = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.95, 1.16) ** 1.5
            x, y = 70 + math.cos(ang) * 50 * rr, 122 + math.sin(ang) * 15 * rr
            xx, yy = pt.p(x, y)
            xx, yy = int(xx), int(yy)
            if 0 <= xx < W and 0 <= yy < H:
                a[yy, xx, :3] = P.C('matcha', rng.choice((2, 3, 3, 4)))
                a[yy, xx, 3] = 255
    m = heap(pt, 70, 122, 50, 52, 'matcha', 0, 6, bumps=((-14, 6, 12, -5), (16, -4, 10, 4), (4, 14, 8, -3)),
             grain=0.14)
    P.inner_outline(a, m, 1, 0)
    if pt.mode != 'thumb':
        # the bamboo scoop resting against the heap, its curled tip loaded with powder
        sc = P.bez((150, 92), (130, 100), (110, 106), (98, 104), n=40)
        sm = tube(pt, sc, 3.2, 2.8, 'comb', 0, 4, dark=1)
        nx_, ny_ = pt.p(126, 100)
        nm = sm & (np.abs(X - nx_) < max(0.6, pt.l(1.2)))
        P.shift_ramp(a, nm, -2)
        P.shift_ramp(a, P.shift(nm, 1, 0) & sm & ~nm, 1)
        tip = P.bez((100, 104), (94, 103), (91, 100), (92, 96), n=12)
        tube(pt, tip, 2.8, 2.0, 'comb', 1, 4, dark=1)
        heap(pt, 96, 103, 7, 5, 'matcha', 2, 6, grain=0.05, seed=9)


import recipe_book_specimens as SP  # noqa: E402  (the repainted processed teas)

PAINTERS = {
    'sencha': SP.sencha,
    'matcha': matcha,
    'hojicha': SP.hojicha,
    'jade_oolong': jade_oolong,
    'red_tea': SP.red_tea,
    'tea_brick': tea_brick,
    'osmanthus': osmanthus,
    'goji': goji,
    'mistberry': mistberry,
    'honey': SP.honey,
    'mint': mint,
    'moon_jasmine': moon_jasmine,
    'silence_root': silence_root,
    'ghostgill': ghostgill,
    'ashpuff': ashpuff,
    'ash_syrup': ash_syrup,
    'lantern_cap': lantern_cap,
    'heartbark': heartbark,
}


def thumb_from(a, size=30, pad=1):
    """A thumbnail made from the finished plate: the whole silhouette boxed down to size, each pixel
    snapped back to a colour the plate already uses, then outlined again, so the pairing and recipe
    thumbnails are the plate itself in miniature."""
    from PIL import Image
    m = a[..., 3] == 255
    ys, xs = np.nonzero(m)
    sub = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(float)
    sub[..., 3] = np.where(sub[..., 3] == 255, 255, 0)
    h, w = sub.shape[:2]
    s = (size - 2 * pad) / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    pm = sub.copy()
    pm[..., :3] *= pm[..., 3:4] / 255
    r = np.array(Image.fromarray(pm.astype(np.uint8), 'RGBA').resize((nw, nh), Image.BOX)).astype(float)
    al = r[..., 3]
    rgb = np.where(al[..., None] > 0, r[..., :3] * 255 / np.maximum(al[..., None], 1), 0)
    pal = np.unique(a[m][:, :3], axis=0).astype(float)
    q = pal[((rgb[..., None, :] - pal[None, None]) ** 2).sum(-1).argmin(-1)]
    out = np.zeros((size, size, 4), np.uint8)
    ox, oy = (size - nw) // 2, (size - nh) // 2
    mm = al > 100
    out[oy:oy + nh, ox:ox + nw][mm, :3] = q[mm]
    out[oy:oy + nh, ox:ox + nw][mm, 3] = 255
    return P.finish(out, 1, 1, 0)


SHADOW_RGB = (72, 48, 44)


def centre(a, dy=0):
    """Move the painted subject so its bounding box sits in the middle of the canvas."""
    m = a[..., 3] == 255
    if not m.any():
        return a
    H, W = m.shape
    ys, xs = np.nonzero(m)
    ox = int(round(W / 2 - (xs.min() + xs.max() + 1) / 2))
    oy = int(round(H / 2 - (ys.min() + ys.max() + 1) / 2)) + dy
    return P.shift(a, ox, oy)


def contact_shadow(a, d=2):
    """The one shadow every specimen casts on its mount: the silhouette, offset down and right (the
    light is top left), translucent warm brown with a softer one-pixel fringe. Same for every plate."""
    m = a[..., 3] == 255
    core = P.shift(m, d, d) & ~m
    fringe = (P.shift(m, d + 1, d + 1) | P.shift(m, d, d + 1) | P.shift(m, d + 1, d)) & ~m & ~core
    out = a.copy()
    out[core, :3] = SHADOW_RGB
    out[core, 3] = 92
    out[fringe, :3] = SHADOW_RGB
    out[fringe, 3] = 44
    return out


_RAW = {}
_FORMS = {}


def _raw(ing, mode, crop, margin=1):
    key = (ing, mode, crop, margin)
    if key not in _RAW:
        fn = PAINTERS[ing]
        pt = Pt(mode, crop, P.rng_of(ing, 'v3').random() * 1e9, margin)
        fn(pt)
        _RAW[key] = P.finish(pt.a, 2, 1, 1 if mode != 'thumb' else 0)
        _FORMS[key] = pt.rec
    return _RAW[key]


def forms(ing, mode, crop, margin=1):
    """The form map that goes with _raw(...): which primitive drew each pixel (0 = none)."""
    _raw(ing, mode, crop, margin)
    return _FORMS[(ing, mode, crop, margin)]


PLATE_MAX, PLATE_MEAN = 134, 118      # every subject: longest side <= 134 px, sqrt(w*h) ~ 118 px


def _subject(ing):
    """The subject's box in plate coordinates (from a first pass at the nominal scale)."""
    base = _raw(ing, 'plate', (0, 0, 150, 150))
    k0 = 148 / 150
    ys, xs = np.nonzero(base[..., 3] == 255)
    return ((xs.min() - 1) / k0, (ys.min() - 1) / k0, (xs.max() + 1 - 1) / k0, (ys.max() + 1 - 1) / k0)


def _plate_crop(ing):
    x0, y0, x1, y1 = _subject(ing)
    w, h = x1 - x0, y1 - y0
    k = min(PLATE_MAX / max(w, h), PLATE_MEAN / math.sqrt(w * h))
    S = 148 / k
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (cx - S / 2, cy - S / 2, cx + S / 2, cy + S / 2)


def _plate(ing):
    """The plate repainted at the scale that gives every specimen the same visual weight."""
    return _raw(ing, 'plate', _plate_crop(ing))


def _plate_forms(ing):
    return forms(ing, 'plate', _plate_crop(ing))


def _ink(ing, raw, k, forms_=None):
    """The pen-and-wash drawing of a painted specimen (recipe_book_hand.inkwash) with its own seed."""
    import recipe_book_hand as HD
    return HD.inkwash(raw, k, P.rng_of(ing, 'ink').randrange(1 << 20), parts=forms_)


def _centred(a, sil, dy=0):
    """Centre the drawing on its canvas by its ink (the subject's outline); the silhouette moves with it."""
    m = a[..., 3] == 255
    if not m.any():
        return a, sil
    H, W = m.shape
    ys, xs = np.nonzero(m)
    ox = int(round(W / 2 - (xs.min() + xs.max() + 1) / 2))
    oy = int(round(H / 2 - (ys.min() + ys.max() + 1) / 2)) + dy
    return P.shift(a, ox, oy), P.shift(sil, ox, oy)


_PAINTED = {}


def _painted(ing, mode):
    if (ing, mode) not in _PAINTED:
        if mode == 'plate':
            raw, fm, k = _plate(ing), _plate_forms(ing), 1.0
        else:
            x0, y0, x1, y1 = _subject(ing)
            crop = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
            mg = 3 if mode == 'card' else 2
            raw, fm = _raw(ing, mode, crop, mg), forms(ing, mode, crop, mg)
            k = 0.56 if mode == 'card' else 0.2
        a = _ink(ing, raw, k, fm)
        sil = raw[..., 3] == 255
        _PAINTED[(ing, mode)] = _centred(a, sil)
    return _PAINTED[(ing, mode)]


def paint(ing, mode):
    """The specimen drawn in pen and wash (ink contour and hatching, transparent washes, its shadow on
    the paper): plate = centred on its 150 px plate at the shared scale; card and thumb = repainted
    natively at their own size and drawn with a finer pen, so nothing is boxed down."""
    return _painted(ing, mode)[0]


def paint_silhouette(ing, mode):
    """The subject's solid silhouette, aligned with paint(ing, mode) (for the locked blind stamp)."""
    return _painted(ing, mode)[1]


def popup_art(ing, h, max_w=None):
    """The specimen repainted natively for a paper pop-up piece: h px tall (narrower if max_w caps its
    width), drawn at that size by the same painter and inked like the plate, so it stays crisp at 1:1."""
    x0, y0, x1, y1 = _subject(ing)
    sw, sh = x1 - x0 + 2, y1 - y0 + 2
    k = h / sh if not max_w else min(h / sh, max_w / sw)
    for _ in range(3):
        W, H = int(math.ceil(sw * k)) + 4, int(math.ceil(sh * k)) + 4
        mode = f'pop{W}x{H}'
        SIZES[mode] = (W, H)
        raw = _raw(ing, mode, (x0 - 1, y0 - 1, x1 + 1, y1 + 1), 2)
        # some painters leave out plate-only extras (loose berries, crumbs): fit what was drawn
        ys, xs = np.nonzero(raw[..., 3] == 255)
        bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        f = min(h / bh, (max_w or 1e9) / bw)
        if f < 1.04:
            break
        k *= f * 0.98
    return _ink(ing, raw, min(1.0, k), forms(ing, mode, (x0 - 1, y0 - 1, x1 + 1, y1 + 1), 2))


def silhouette(a, rng):
    """The locked state: an ink blot in the shape of the thing, with splatter and a bleed halo."""
    m = P.alpha(a)
    H, W = m.shape
    out = P.canvas(W, H)
    blot = P.dilate(m, 1) | (P.dilate(m, 2) & (P.vnoise(W, H, 2.5, rng, 1) > 0.2))
    P.put(out, blot, P.C('sepia', 1))
    P.put(out, blot & ~P.erode(blot, 1) & (P.vnoise(W, H, 2, rng, 1) > 0), P.C('sepia', 2))
    for _ in range(int(W * H / 160)):
        x, y = rng.randrange(W), rng.randrange(H)
        r = rng.choice((0.6, 0.8, 1.2, 1.6))
        if P.dilate(blot, 5)[y, x] and not blot[y, x]:
            P.put(out, P.ellipse(W, H, x + 0.5, y + 0.5, r, r), P.C('sepia', rng.choice((1, 2))))
    # a soft wet sheen on the blot (lighter ink pooled at an edge)
    sheen = blot & P.shift(~blot, 2, 2) & ~P.shift(~blot, 1, 1)
    P.put(out, sheen, P.C('sepia', 3))
    return out


# ======================================================================================= form recording
def _recorded(fn):
    """Wrap a drawing primitive so the pixels it changes are marked as one form on pt.rec (the
    outermost call wins: a leaf that draws its own midrib is still one leaf)."""
    def w(pt, *a, **k):
        rec = getattr(pt, 'rec', None)
        if rec is None:
            return fn(pt, *a, **k)
        before = pt.a.copy()
        r = fn(pt, *a, **k)
        ch = (pt.a != before).any(-1)
        if ch.any():
            pt.rec_n += 1
            rec[ch] = pt.rec_n
        return r
    w.__wrapped__ = fn
    w.__name__ = fn.__name__
    w.__doc__ = fn.__doc__
    return w


for _n in ('leaf', 'tube', 'sphere', 'blob', 'heap', 'blossom4', 'star5'):
    globals()[_n] = _recorded(globals()[_n])
SP.ribbon = _recorded(SP.ribbon)
