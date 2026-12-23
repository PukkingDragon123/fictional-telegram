"""The ledger's small pen drawings, animated: every frame is its own drawing at its final size.

Each icon is a function that draws one pose with a dip pen (strokes whose width follows the pen's
direction against a slanted nib, landing heavier and lifting thin) and drops a little watercolour
in it, laid a pixel off the line as a hand-coloured print is. A pose is a dict of numbers; the action
is a run of poses worked out from springs (anticipation, the action, overshoot and settle), so the
motion has weight. Every frame is redrawn from its pose with its own small wobble of the hand, so even
the resting icon "boils" a little when its three rest drawings are cycled.

    strip(name, ...)      -> (RGBA strip, meta)  frames laid left to right: rest0..rest2, act0..actN-1
    export(out_dir)       writes <name>.png strips and icons.json (frame size, counts, fps)
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

import recipe_book_paint as P

INK = (34, 24, 32)
PAPER = (226, 206, 166)
SS = 4


def mix(a, b, t):
    return tuple(int(round(x * (1 - t) + y * t)) for x, y in zip(a, b))


# ------------------------------------------------------------------------------------ motion
def spring(t, f=2.0, z=0.4):
    """Step response of a damped spring: 0 -> 1 with overshoot."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi * f
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))


def ring(t, f=2.0, z=0.35):
    """An impulse: a kick that rings down (starts at 0, first lobe positive, peak ~1)."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi * f
    wd = w * math.sqrt(1 - z * z)
    return math.exp(-z * w * t) * math.sin(wd * t) / math.exp(-z * w * (math.pi / 2 / wd))


def settle(t, f=2.0, z=0.4):
    """A released displacement ringing down from 1 to 0."""
    if t <= 0:
        return 1.0
    w = 2 * math.pi * f
    wd = w * math.sqrt(1 - z * z)
    return math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, t):
    return a + (b - a) * t


def rot(p, c, deg):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def bz(*ps, n=16):
    t = np.linspace(0, 1, n)[:, None]
    ps = [np.array(p, float) for p in ps]
    if len(ps) == 3:
        r = (1 - t) ** 2 * ps[0] + 2 * (1 - t) * t * ps[1] + t * t * ps[2]
    else:
        r = (1 - t) ** 3 * ps[0] + 3 * (1 - t) ** 2 * t * ps[1] + 3 * (1 - t) * t * t * ps[2] + t ** 3 * ps[3]
    return [tuple(q) for q in r]


def arc(cx, cy, rx, ry, a0, a1, n=None, tilt=0.0):
    n = n or max(6, int(abs(a1 - a0) / 9))
    out = []
    for a in np.linspace(a0, a1, n):
        x, y = rx * math.cos(math.radians(a)), ry * math.sin(math.radians(a))
        if tilt:
            x, y = x * math.cos(math.radians(tilt)) - y * math.sin(math.radians(tilt)), x * math.sin(math.radians(tilt)) + y * math.cos(math.radians(tilt))
        out.append((cx + x, cy + y))
    return out


def part(pts, u0, u1):
    """The run of a polyline from fraction u0 to u1 of its length (for lines drawn on)."""
    pts = np.asarray(pts, float)
    if len(pts) < 2 or u1 <= u0:
        return []
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(L[-1] * u0, L[-1] * min(1, u1), max(2, int(L[-1] * (u1 - u0) / 0.4) + 2))
    return list(zip(np.interp(s, L, pts[:, 0]), np.interp(s, L, pts[:, 1])))


# ------------------------------------------------------------------------------------ the pen
class Pen:
    """One drawing. Coordinates are in design units (k scales them to pixels, origin o)."""

    def __init__(self, W, H, seed, k=1.0, o=(0.0, 0.0), ink=INK, light=None, jit=0.3, reg=(1, 0), nib=38, wscale=1.0):
        self.W, self.H, self.k, self.o = W, H, k, o
        self.rng = random.Random(seed)
        self.ink = ink
        self.light = light or mix(ink, PAPER, 0.5)
        self.jit, self.reg, self.nib, self.ws = jit, reg, math.radians(nib), wscale
        self.cov = np.zeros((H * SS, W * SS), np.float32)
        self.layers = []          # (cov, col, light) strokes in another colour, drawn after the ink
        self.washes = []

    def T(self, p):
        return (self.o[0] + p[0] * self.k, self.o[1] + p[1] * self.k)

    def _jitter(self, pts):
        """The hand's own wobble: the line's two ends land a little off, and it bows slightly."""
        r, j = self.rng, self.jit
        pts = np.asarray([self.T(p) for p in pts], float)
        if len(pts) < 2 or j <= 0:
            return pts
        a, b = np.array([r.gauss(0, j), r.gauss(0, j)]), np.array([r.gauss(0, j), r.gauss(0, j)])
        u = np.linspace(0, 1, len(pts))[:, None]
        bow = r.gauss(0, j * 0.8)
        d = pts[-1] - pts[0]
        nrm = np.array([-d[1], d[0]]) / max(1e-6, np.linalg.norm(d))
        return pts + a * (1 - u) + b * u + nrm * bow * np.sin(u * math.pi)

    def line(self, pts, w=1.35, col=None, blot=0.35, lift=0.3, closed=False, press=1.0, layer=None):
        """A pen stroke. w: its weight in px (before the nib's angle and the hand's pressure)."""
        if len(pts) < 2:
            return
        if closed:
            pts = list(pts) + [pts[0], pts[1]] if len(pts) > 2 else pts
        q = self._jitter(pts)
        q = P.resample(q, 0.22)
        n = len(q)
        if n < 2:
            return
        tang = np.gradient(q, axis=0)
        ang = np.arctan2(tang[:, 1], tang[:, 0])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        L = max(1e-6, s[-1])
        u = s / L
        pr = press * (1 + self.rng.uniform(-0.08, 0.08))
        wd = w * self.ws * pr * (0.72 + 0.42 * np.abs(np.sin(ang - self.nib)))
        wd = wd + blot * np.exp(-s / 1.1) - lift * w * np.clip((u - 0.72) / 0.28, 0, 1)
        wd = np.maximum(0.55, wd)
        tgt = self.cov if (col is None and layer is None) else np.zeros_like(self.cov)
        Hs, Ws = tgt.shape
        for (x, y), ww in zip(q * SS, wd):
            rr = ww / 2 * SS
            x0, x1 = int(max(0, x - rr - 1)), int(min(Ws, x + rr + 2))
            y0, y1 = int(max(0, y - rr - 1)), int(min(Hs, y + rr + 2))
            if x0 >= x1 or y0 >= y1:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= rr * rr
            tgt[y0:y1, x0:x1] = np.maximum(tgt[y0:y1, x0:x1], d)
        if tgt is not self.cov:
            c = col or self.ink
            self.layers.append((tgt, c, mix(c, PAPER, 0.45) if layer is None else layer))

    def dot(self, p, r=0.7, col=None):
        x, y = self.T(p)
        self.line([(x / self.k - self.o[0] / self.k - 0.01, y / self.k - self.o[1] / self.k), (x / self.k - self.o[0] / self.k + 0.01, y / self.k - self.o[1] / self.k)],
                  w=2 * r / max(1e-6, self.ws), col=col, blot=0, lift=0)

    def _polymask(self, poly):
        im = Image.new('L', (self.W * SS, self.H * SS), 0)
        ImageDraw.Draw(im).polygon([tuple(np.array(self.T(p)) * SS) for p in poly], fill=255)
        return np.array(im, np.float32) / 255

    def fill(self, poly):
        """Solid ink inside poly (a filled shape in the one-ink drawings)."""
        self.cov = np.maximum(self.cov, self._polymask(poly))

    def erase(self, poly):
        self.cov = np.minimum(self.cov, 1 - self._polymask(poly))

    def wash(self, poly=None, col=(200, 160, 100), mask=None, pool=True, miss=0.35, reg=None):
        """Watercolour dropped in: one flat tone a pixel off the line, darker where it pooled at its far
        edge, a spot or two missed near the lit edge."""
        W, H = self.W, self.H
        if mask is None:
            im = Image.new('L', (W * SS, H * SS), 0)
            pts = [tuple(np.array(self.T(p)) * SS + self.rng.gauss(0, self.jit * SS * 0.6)) for p in poly]
            ImageDraw.Draw(im).polygon(pts, fill=255)
            m = np.array(im, np.float32).reshape(H, SS, W, SS).mean((1, 3)) > 110
        else:
            m = mask
        dx, dy = reg or self.reg
        m = P.shift(m, dx, dy)
        self.washes.append((m, col, pool, miss))

    def render(self):
        W, H = self.W, self.H
        a = np.zeros((H, W, 4), np.uint8)
        X, Y = P.grid(W, H)
        for m, col, pool, miss in self.washes:
            if not m.any():
                continue
            mm = m.copy()
            if miss:
                edge = m & ~P.erode(m, 1)
                lit = edge & ~P.shift(m, 1, 1)
                nz = P.vnoise(W, H, 1.8, self.rng, 1)
                mm &= ~(lit & (nz > 1 - miss * 1.6))
            a[mm, :3] = col
            a[mm, 3] = 255
            if pool:
                far = mm & ~P.shift(mm, -1, -1)
                a[far, :3] = mix(col, (90, 60, 50), 0.28)
        c = self.cov.reshape(H, SS, W, SS).mean((1, 3))
        full, half = c >= 0.5, (c >= 0.2) & (c < 0.5)
        a[half & (a[..., 3] == 0), :3] = self.light
        a[half & (a[..., 3] == 0), 3] = 255
        a[half & (a[..., 3] > 0) & ~full, :3] = np.clip(a[half & (a[..., 3] > 0) & ~full, :3].astype(int) * 0.6 + np.array(self.ink) * 0.4, 0, 255)
        a[full, :3] = self.ink
        a[full, 3] = 255
        for cv, col, light in self.layers:
            c2 = cv.reshape(H, SS, W, SS).mean((1, 3))
            f2, h2 = c2 >= 0.5, (c2 >= 0.25) & (c2 < 0.5)
            if light is not False:
                a[h2 & ~full, :3] = light
                a[h2 & ~full, 3] = 255
            a[f2, :3] = col
            a[f2, 3] = 255
        return a


# ------------------------------------------------------------------------------------ the drawings
WASH = {
    'flame': (236, 150, 74), 'flame_in': (250, 214, 120), 'drop': (130, 168, 200), 'moon': (238, 214, 146),
    'sun': (242, 196, 96), 'stone': (170, 160, 150), 'clock': (232, 214, 172), 'thermo': (196, 70, 54),
    'leaf': (128, 166, 76), 'blossom': (234, 168, 170), 'root': (198, 150, 104), 'cup': (128, 152, 132),
    'tea': (168, 132, 64), 'quill': (230, 220, 196), 'seal': (176, 46, 38), 'gold': (240, 198, 92),
}
RED = (168, 40, 34)


def d_flame(p, s):
    cx, by = 11 + s.get('x', 0), 22.5
    h, w, ln, cu = 17.5 * s.get('h', 1), 6.2 * s.get('w', 1), s.get('lean', 0), s.get('curl', 0)
    tg = s.get('tongue', 1.0)
    T = (cx + ln, by - h)
    # the left flank throws a second, lower tip, then dips in under the main one
    S2 = (cx - w * 0.78 + ln * 0.45, by - h * (0.50 + 0.12 * tg))
    N = (cx - w * 0.22 + ln * 0.5, by - h * 0.47)
    left = bz((cx - 0.5, by), (cx - w * 1.3, by - h * 0.14), (cx - w * 1.15, by - h * 0.36), S2, n=14) + \
        bz(S2, (cx - w * 0.55 + ln * 0.5, by - h * 0.46), N, n=6)[1:] + \
        bz(N, (cx - w * 0.1 + ln * 0.6, by - h * 0.72), T, n=10)[1:]
    right = bz(T, (cx + w * 0.35 + ln * 0.7 + cu, by - h * 0.58), (cx + w * 1.3, by - h * 0.22), (cx + 0.6, by), n=22)
    inner_h = h * 0.5 * s.get('ih', 1)
    Ti = (cx + ln * 0.45 + 0.6, by - 1.4 - inner_h)
    inner = bz((cx - 0.2, by - 1.3), (cx - w * 0.6, by - 1.3 - inner_h * 0.3), Ti, n=12) + \
        bz(Ti, (cx + w * 0.62, by - 1.3 - inner_h * 0.35), (cx + 0.4, by - 1.1), n=12)[1:]
    p.wash(left + right[1:], WASH['flame'])
    p.wash(inner, WASH['flame_in'], pool=False, miss=0)
    p.line(left, 1.4)
    p.line(right, 1.25)
    p.line(inner, 1.0, col=(176, 84, 40), blot=0.1)
    for sp in s.get('sparks', []):
        x, y, r = sp
        if r > 0.9:
            p.line([(x - 1.2, y), (x + 1.2, y)], 1.0, col=(214, 108, 40), blot=0, lift=0)
            p.line([(x, y - 1.2), (x, y + 1.2)], 1.0, col=(214, 108, 40), blot=0, lift=0)
            p.dot((x, y), 0.55, col=(250, 214, 120))
        else:
            p.dot((x, y), 0.6, col=(214, 108, 40))


def a_flame():
    out = []
    for i in range(12):
        s = {}
        if i == 0:
            s = dict(h=0.86, w=1.12, lean=-0.6, tongue=0.6)
        elif i == 1:
            s = dict(h=0.78, w=1.2, lean=-1.3, tongue=0.3, ih=0.8)
        elif i == 2:
            s = dict(h=1.14, w=0.92, lean=1.4, curl=0.5, tongue=1.3)
        elif i == 3:
            s = dict(h=1.26, w=0.84, lean=2.5, curl=1.2, tongue=1.6, ih=1.2)
        else:
            tau = (i - 3) / 12
            e = settle(tau, 2.1, 0.32)
            s = dict(h=1 + 0.24 * e, w=1 - 0.14 * e, lean=2.6 * settle(tau, 1.7, 0.3), curl=1.2 * e, tongue=1 + 0.6 * e, ih=1 + 0.2 * e)
        sp = []
        if 3 <= i <= 10:
            k = i - 3
            x0, y0 = 11 + 2.5, 22.5 - 17.5 * 1.26
            sp.append((x0 + 1.7 * k, y0 + 0.5 - 2.6 * k + 0.42 * k * k, 1.0 if k < 4 else 0.6))
            if k >= 1:
                k2 = k - 1
                sp.append((x0 - 0.5 - 1.1 * k2, y0 + 1.5 - 1.8 * k2 + 0.4 * k2 * k2, 0.6 if k2 < 3 else 0.4))
        s['sparks'] = [q for q in sp if q[1] > 0.6 and 0.8 < q[0] < 21.2]
        out.append(s)
    return out


def _teardrop(cx, top, a, L, n=34):
    pts = []
    for t in np.linspace(0, 2 * math.pi, n):
        x = cx + a * math.sin(t) * abs(math.sin(t / 2)) ** 1.1
        y = top + L * (1 - math.cos(t)) / 2
        pts.append((x, y))
    return pts


def d_drop(p, s):
    cx, gy = 10, 21.5
    # the puddle it lands in
    pw = s.get('pw', 3.0)
    if pw > 0:
        pud = bz((cx - pw, gy), (cx, gy + 0.9), (cx + pw, gy), n=10)
        p.line(pud, 1.0, blot=0.1, press=0.9)
    if s.get('drop', 1) > 0:
        a, L, top = 5.2 * s.get('a', 1), 14.0 * s.get('L', 1), 2.0 + s.get('y', 0) + (1 - s.get('L', 1)) * 14 * s.get('anchor', 0)
        sc = s.get('drop', 1)
        if sc < 1:
            a, L = a * sc, L * sc
        pts = _teardrop(cx, top, a, L)
        p.wash(pts, WASH['drop'])
        p.line(pts[:18], 1.4)
        p.line(pts[17:] + [pts[0]], 1.25, blot=0.1)
        if sc > 0.6:
            hl = arc(cx - a * 0.1, top + L * 0.64, a * 0.45, L * 0.2, 175, 245, 6)
            p.line(hl, 0.8, col=(236, 240, 232), blot=0, lift=0.3, layer=False)
    if s.get('splash'):
        sw, sh = s['splash']
        crown = bz((cx - sw, gy), (cx - sw * 0.6, gy - sh), (cx - sw * 0.25, gy - 0.3), n=8)
        crown2 = bz((cx + sw, gy), (cx + sw * 0.6, gy - sh), (cx + sw * 0.25, gy - 0.3), n=8)
        flat = bz((cx - sw * 1.1, gy + 0.2), (cx, gy - 1.8), (cx + sw * 1.1, gy + 0.2), n=10)
        p.wash(flat + [(cx, gy + 0.6)], WASH['drop'], pool=False, miss=0)
        p.line(flat, 1.2)
        p.line(crown, 1.2, blot=0.2)
        p.line(crown2, 1.2, blot=0.2)
    for (x, y) in s.get('beads', []):
        p.dot((x, y), 0.75)


def a_drop():
    out = []
    keys = [dict(a=1.06, L=1.04, anchor=0.0), dict(a=1.14, L=1.1), dict(a=1.08, L=1.22, y=0.6),
            dict(a=0.86, L=1.3, y=2.0), dict(a=0.82, L=1.22, y=4.6, pw=3.6),
            dict(drop=0, splash=(5.5, 3.0), pw=0), dict(drop=0, splash=(6.5, 4.2), pw=0, beads=[(3.0, 14.6), (17.0, 14.2)]),
            dict(drop=0, splash=(6.0, 2.0), pw=0, beads=[(2.0, 13.4), (18.2, 13.6)]),
            dict(drop=0, pw=5.5, beads=[(1.6, 15.8), (18.6, 16.0)]),
            dict(drop=0.35, pw=4.6, beads=[(1.6, 20.6), (18.5, 20.8)]),
            dict(drop=0.72, pw=4.0), dict(a=1.12, L=0.94, pw=3.4), dict(a=0.96, L=1.03, pw=3.0)]
    for k in keys:
        out.append(k)
    return out


def _crescent(p, cx, cy, R, ang, fill=True):
    # the dark limb: a circle of nearly the same size, set off along ang
    off = 3.6
    ix, iy = cx + off * math.cos(math.radians(ang)), cy + off * math.sin(math.radians(ang))
    r2 = R * 0.9
    # where the two circles meet
    d = off
    a_ = (R * R - r2 * r2 + d * d) / (2 * d)
    hh = math.sqrt(max(0.0, R * R - a_ * a_))
    phi = math.degrees(math.atan2(hh, a_))
    outer = arc(cx, cy, R, R, ang + phi, ang + 360 - phi, 30)
    # inner arc: angles on the inner circle facing the moon's centre
    bx, by = cx + a_ * math.cos(math.radians(ang)), cy + a_ * math.sin(math.radians(ang))
    q1 = (bx + hh * math.cos(math.radians(ang + 90)), by + hh * math.sin(math.radians(ang + 90)))
    q2 = (bx - hh * math.cos(math.radians(ang + 90)), by - hh * math.sin(math.radians(ang + 90)))
    t1 = math.degrees(math.atan2(q1[1] - iy, q1[0] - ix))
    t2 = math.degrees(math.atan2(q2[1] - iy, q2[0] - ix))
    while t2 < t1:
        t2 += 360
    # take the arc that runs through the side facing the centre (angle ang + 180)
    mid = (t1 + t2) / 2
    if math.cos(math.radians(mid - (ang + 180))) < 0:
        t1, t2 = t2, t1 + 360
    inner = arc(ix, iy, r2, r2, t2, t1, 24)
    W, H = p.W, p.H
    X, Y = P.grid(W, H)
    k, o = p.k, p.o
    m = (np.hypot(X - (o[0] + cx * k), Y - (o[1] + cy * k)) < R * k) & (np.hypot(X - (o[0] + ix * k), Y - (o[1] + iy * k)) > r2 * k)
    if fill:
        p.wash(mask=m, col=WASH['moon'])
    p.line(outer, 1.45)
    p.line(inner, 1.15, blot=0.15)
    return outer


def d_moon(p, s):
    cx, cy = 10 + s.get('x', 0), 11.5 + s.get('y', 0)
    ang = s.get('rot', 0)
    _crescent(p, cx, cy, 7.4, -18 + ang)
    # two craters, pricked with the pen
    for (u, v) in ((-3.8, 1.5), (-2.0, 4.6)):
        q = rot((cx + u, cy + v), (cx, cy), ang)
        p.dot(q, 0.5, col=(150, 120, 70))
    st = s.get('star', 0.0)
    sx, sy = 17.2, 4.4
    if st <= 0.2:
        p.dot((sx, sy), 0.55)
    else:
        r = 0.8 + 1.9 * st
        p.line([(sx - r, sy), (sx + r, sy)], 0.95, blot=0, lift=0.4)
        p.line([(sx, sy - r), (sx, sy + r)], 0.95, blot=0, lift=0.4)
        if st > 0.7:
            p.wash([(sx - 0.9, sy), (sx, sy - 0.9), (sx + 0.9, sy), (sx, sy + 0.9)], WASH['gold'], pool=False, miss=0, reg=(0, 0))


def a_moon():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            r = -6
        elif i == 1:
            r = -10
        else:
            r = 24 * settle((i - 2) / 12 - 0.02, 1.5, 0.28) * (1 if i > 2 else 0.85)
        st = 0.0
        if 5 <= i <= 10:
            st = [0.4, 1.0, 0.75, 1.1, 0.5, 0.2][i - 5]
        out.append(dict(rot=r, y=-abs(r) * 0.03, x=-r * 0.04, star=st))
    return out


def d_sun(p, s):
    cx, cy = 11, 11
    r = 4.4 * s.get('r', 1)
    sq = s.get('sq', 1.0)
    disc = arc(cx, cy, r / math.sqrt(sq), r * math.sqrt(sq), -60, 300, 22)
    p.wash(disc, WASH['sun'])
    p.line(disc, 1.4)
    lens = s.get('rays', [2.6] * 8)
    for kk, ln in enumerate(lens):
        if ln <= 0.3:
            continue
        a = math.radians(-90 + kk * 45 + (4 if kk % 2 else -3))
        r0 = r + 1.9
        pts = []
        for u in np.linspace(0, 1, 6):
            rr = r0 + ln * u
            wob = (0.5 * math.sin(u * math.pi * 2) if kk % 2 else 0.0)
            pts.append((cx + math.cos(a) * rr - math.sin(a) * wob, cy + math.sin(a) * rr + math.cos(a) * wob))
        p.line(pts, 1.3 if kk % 2 == 0 else 1.1, blot=0.2)
    # a face of warm dots? no: two pen flecks of light on the disc
    p.dot((cx - 1.4, cy - 1.3), 0.45, col=(250, 236, 190))


def a_sun():
    out = []
    for i in range(12):
        t = i / 12
        if i <= 1:
            out.append(dict(r=0.9 - 0.04 * i, sq=1.05 + 0.04 * i, rays=[2.6 - 0.9 * (i + 1)] * 8))
            continue
        rays = []
        for kk in range(8):
            tk = 0.14 + kk * 0.055
            v = 0.8 + 1.8 * spring(t - tk, 2.6, 0.38)
            rays.append(v if t >= tk else 0.8)
        rr = 1 + 0.1 * ring(t - 0.12, 2.4, 0.45)
        out.append(dict(r=rr, sq=1 - 0.05 * ring(t - 0.12, 2.4, 0.45), rays=rays))
    return out


STONE = [(-6.2, 1.6), (-5.4, -2.2), (-2.0, -4.4), (2.6, -4.0), (6.0, -1.6), (6.6, 1.4), (4.6, 3.6), (-1.0, 4.0), (-4.8, 3.4)]


def d_stone(p, s):
    cx, gy = 11 + s.get('x', 0), 17.5
    sx, sy, rr, y = s.get('sx', 1), s.get('sy', 1), s.get('rot', 0), s.get('y', 0)
    by = gy - 4.0 * sy + y
    pts = [rot((cx + u * sx, by + v * sy), (cx, by), rr) for u, v in STONE]
    sm = []
    n = len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        sm += bz(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b, ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2), n=6)[:-1]
    # its shadow on the ground, tighter and paler as it leaves it
    hgt = -y
    sw = max(1.5, 6.5 * sx - hgt * 0.55)
    p.line([(cx - sw, gy + 1.2), (cx + sw, gy + 1.2)], 1.0 if hgt < 2 else 0.8, col=(132, 106, 84), blot=0, lift=0.2)
    p.wash(sm, WASH['stone'])
    p.line(sm[: len(sm) * 6 // 10], 1.5)
    p.line(sm[len(sm) * 6 // 10 - 1:] + [sm[0]], 1.25, blot=0.1)
    # a crack and the grain
    crack = [rot((cx + u * sx, by + v * sy), (cx, by), rr) for u, v in ((1.2, -3.2), (0.4, -1.2), (1.4, 0.6))]
    p.line(crack, 0.95, blot=0, lift=0.4)
    for (u, v) in ((-3.0, 1.6), (3.4, 1.8)):
        p.dot(rot((cx + u * sx, by + v * sy), (cx, by), rr), 0.45, col=(110, 96, 90))
    for (x, yy, r) in s.get('crumbs', []):
        p.dot((x, yy), r, col=(96, 70, 52))


def a_stone():
    out = []
    keys = [dict(sx=1.1, sy=0.86), dict(sx=1.16, sy=0.78), dict(sx=0.9, sy=1.14, y=-2.4, rot=-3),
            dict(sx=0.96, sy=1.05, y=-5.2, rot=4), dict(sx=1.0, sy=1.0, y=-6.0, rot=9), dict(sx=0.97, sy=1.04, y=-4.4, rot=12),
            dict(sx=1.22, sy=0.76, y=0, rot=4), dict(sx=0.94, sy=1.07, y=-1.2, rot=-2), dict(sx=1.05, sy=0.95, rot=1),
            dict(sx=0.99, sy=1.01), dict(sx=1.0, sy=1.0), dict(sx=1.0, sy=1.0)]
    for i, k in enumerate(keys):
        cr = []
        if i >= 6:
            f = i - 6
            for (vx, vy, x0, r) in ((-1.5, -2.1, 4.6, 0.7), (1.7, -1.6, 17.4, 0.6), (-0.7, -2.8, 6.4, 0.5)):
                x, y = x0 + vx * f, 18.0 + vy * f + 0.75 * f * f
                if y > 18.5:
                    y = 18.5
                    x = x0 + vx * min(f, 3)
                cr.append((x, y, r if f < 5 else r * 0.8))
        k['crumbs'] = cr
        out.append(k)
    return out


def d_clock(p, s):
    cx, cy = 11, 12 + s.get('y', 0)
    R = 7.6 * s.get('r', 1)
    sq = s.get('sq', 1)
    face = arc(cx, cy, R * sq, R / sq, -80, 285, 30)
    p.wash(face, WASH['clock'])
    p.line(face, 1.5)
    # the bow and crown of a pocket watch
    bow = arc(cx, cy - R / sq - 1.6, 1.8, 1.4, 180, 360, 8)
    p.line(bow, 1.05, blot=0)
    p.line([(cx, cy - R / sq - 0.2), (cx, cy - R / sq + 0.7)], 1.3, blot=0)
    for kk in range(4):
        a = math.radians(kk * 90)
        p.line([(cx + math.cos(a) * (R - 2.2), cy + math.sin(a) * (R - 2.2) / sq), (cx + math.cos(a) * (R - 1.2), cy + math.sin(a) * (R - 1.2) / sq)], 1.0, blot=0, lift=0)
    m = math.radians(s.get('m', -40))
    h = math.radians(s.get('hh', -150))
    p.line([(cx, cy), (cx + math.cos(m) * (R - 2.0), cy + math.sin(m) * (R - 2.0))], 1.1, blot=0.25)
    p.line([(cx, cy), (cx + math.cos(h) * (R - 3.6), cy + math.sin(h) * (R - 3.6))], 1.55, blot=0.25)
    p.dot((cx, cy), 0.75)


def a_clock():
    """Wound: the minute hand pulls back, whirls twice round, runs past its mark and ticks back."""
    out = []
    m0, h0 = -40, -150
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(m=m0 - 22, hh=h0 - 3, sq=1.04))
            continue
        if i <= 6:
            mm = m0 - 22 + (720 + 22 + 26) * ease(i / 6.0)
        else:
            mm = m0 + 720 + 26 * settle((i - 6) / 12, 2.6, 0.35)
        hh = h0 + 30 * math.sin(min(1.0, t * 1.4) * math.pi)
        y = -1.2 if i == 7 else (0.4 if i == 8 else 0)
        sq = 0.96 if i == 7 else (1.06 if i == 8 else 1)
        out.append(dict(m=mm, hh=hh, y=y, sq=sq))
    return out


def d_thermo(p, s):
    cx = 8 + s.get('x', 0)
    top, bot, rb = 2.2, 15.2, 3.4
    by = bot + rb - 0.6
    tube_l = [(cx - 2.0, bot + 0.2), (cx - 2.1, top + 1.6)]
    cap = arc(cx, top + 1.6, 2.05, 1.8, 180, 360, 10)
    tube_r = [(cx + 2.0, top + 1.6), (cx + 2.05, bot + 0.2)]
    bulb = arc(cx, by, rb * s.get('b', 1), rb * s.get('b', 1), -52, 232, 22)
    lev = s.get('lev', 0.55)
    ly = bot - (bot - top - 1.2) * lev
    p.wash(arc(cx, by, rb * s.get('b', 1) - 0.4, rb * s.get('b', 1) - 0.4, 0, 360, 16), WASH['thermo'], reg=(0, 0), miss=0)
    p.line([(cx + 0.1, by - 0.6), (cx + 0.1 + s.get('wob', 0) * 0.5, ly)], 1.9, col=RED, blot=0, lift=0)
    if lev > 0.92:
        p.dot((cx + s.get('wob', 0) * 0.6, ly - 0.4), 0.9, col=RED)
    p.line(tube_l + cap + tube_r, 1.25)
    p.line(bulb, 1.45)
    for kk in range(4):
        y = top + 3.2 + kk * 2.8
        p.line([(cx + 3.2, y), (cx + 4.6 + (0.9 if kk % 2 == 0 else 0), y)], 0.95, blot=0, lift=0.3)
    p.dot((cx - 1.3, by - 1.2), 0.5, col=(246, 210, 190))


def a_thermo():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(lev=0.45, b=1.06))
            continue
        if i <= 4:
            lev = 0.45 + 0.6 * spring(t - 0.05, 2.6, 0.32)
        else:
            lev = 1.0 + 0.06 * settle(t - 0.4, 3.0, 0.3)
        if i >= 8:
            lev = 0.55 + (lev - 0.55) * settle((i - 8) / 12, 1.2, 0.7)
        wob = 0.8 * ring(t - 0.3, 3.4, 0.3)
        out.append(dict(lev=min(1.04, lev), wob=wob, x=0.35 * ring(t - 0.32, 3.4, 0.35), b=1 + 0.06 * ring(t - 0.05, 2.0, 0.5)))
    return out


def d_leaf(p, s):
    base = (3.0, 17.5)
    o, sw, cu = s.get('o', 1.0), s.get('rot', 0), s.get('curl', 0)
    tip = (16.8 - cu * 0.6, 3.0 + cu * 1.2)
    R = lambda q: rot(q, base, sw)
    # the blade: two edges bowing out from the midrib, as wide as it has opened
    def edge(sg, wv):
        c = (9.6 - sg * 5.6 * wv, 10.4 - sg * 5.0 * wv)
        return [R(q) for q in bz((3.6, 16.2), c, tip, n=18)]
    up, lo = edge(1, o), edge(-1, 0.25 + 0.75 * o)
    mid = [R(q) for q in bz(base, (8.6 + cu * 0.4, 11.0 + cu * 0.4), tip, n=16)]
    p.wash(up + lo[::-1], WASH['leaf'])
    p.line(up, 1.3)
    p.line(lo, 1.2, blot=0.15)
    p.line([R((1.0, 19.6)), R((3.6, 16.4))], 1.3, blot=0)
    if o > 0.55:
        p.line(mid[3:-2], 0.8, blot=0, lift=0.5, col=(60, 84, 40))
    if o > 0.75:
        for kk, uu in enumerate((0.36, 0.56, 0.74)):
            i = int(uu * (len(mid) - 1))
            mx, my = mid[i]
            for sg in (1, -1):
                ln = (2.4 - kk * 0.5) * (o if sg > 0 else 0.8)
                a = math.radians(-45 + sw - sg * 50)
                p.line([(mx, my), (mx + math.cos(a) * ln, my + math.sin(a) * ln)], 0.75, blot=0, lift=0.5, col=(60, 84, 40))


def a_leaf():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(o=0.7, rot=3, curl=0.8))
        elif i == 1:
            out.append(dict(o=0.45, rot=6, curl=1.6))
        else:
            tt = (i - 2) / 12
            out.append(dict(o=0.45 + 0.55 * spring(tt, 2.2, 0.32), rot=6 - 11 * spring(tt, 1.6, 0.3) + 5 * spring(tt - 0.25, 1.4, 0.5),
                            curl=1.6 * settle(tt, 2.0, 0.4)))
    return out


def d_blossom(p, s):
    cx, cy = 10, 10
    o, tw = s.get('o', 1.0), s.get('tw', 0)
    pets = []
    for kk in range(5):
        a = -90 + kk * 72 + tw + (3 if kk % 2 else -2)
        rr = 1.2 + 3.3 * o
        px, py = cx + math.cos(math.radians(a)) * rr, cy + math.sin(math.radians(a)) * rr
        ps = 2.2 + 1.1 * min(1.2, o)
        lobe = arc(px, py, ps, ps * 0.92, a - 135, a + 135, 14, )
        # a small notch at the petal's tip
        lobe = [(x, y) for (x, y) in lobe]
        pets.append((a, px, py, ps, lobe))
    for a, px, py, ps, lobe in pets:
        p.wash(lobe, WASH['blossom'], pool=True, miss=0.2)
    for kk, (a, px, py, ps, lobe) in enumerate(pets):
        p.line(lobe, 1.3 if kk % 2 == 0 else 1.15, blot=0.15)
        if o > 0.6:
            nx, ny = cx + math.cos(math.radians(a)) * (1.2 + 3.3 * o + ps * 0.9), cy + math.sin(math.radians(a)) * (1.2 + 3.3 * o + ps * 0.9)
            p.line([(nx, ny), (nx - math.cos(math.radians(a)) * 0.9, ny - math.sin(math.radians(a)) * 0.9)], 0.9, blot=0, lift=0)
    heart = arc(cx, cy, 1.7, 1.7, 0, 360, 10)
    p.wash(heart, (226, 170, 66), pool=False, miss=0, reg=(0, 0))
    for kk in range(5):
        a = math.radians(-54 + kk * 72 + tw)
        p.dot((cx + math.cos(a) * 1.5, cy + math.sin(a) * 1.5), 0.5, col=(150, 90, 30))


def a_blossom():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(o=0.82, tw=-4))
        elif i == 1:
            out.append(dict(o=0.5, tw=-9))
        else:
            tt = (i - 2) / 12
            out.append(dict(o=0.5 + 0.5 * spring(tt, 2.1, 0.3), tw=-9 + 9 * spring(tt, 1.6, 0.4)))
    return out


def d_root(p, s):
    g, wg, bob = s.get('g', 1.0), s.get('wig', 0.0), s.get('bob', 0)
    cx = 10
    tipx = cx - 1.0 - wg * 0.8
    L = bz((cx - 2.4, 5.0), (cx - 2.2, 11.0), (cx - 0.6, 15.6), (tipx, 19.6), n=16)
    Rr = bz((tipx, 19.6), (cx + 0.6, 15.0), (cx + 2.6, 10.6), (cx + 2.2, 5.0), n=16)
    p.wash(L + Rr[1:], WASH['root'])
    p.line(L, 1.25)
    p.line(Rr, 1.1, blot=0.1)
    p.line(arc(cx, 5.0, 2.4, 0.9, 180, 360, 8), 1.0, blot=0)
    # the rings of the root's skin
    for yy in (8.2, 11.0, 13.8):
        w_ = 2.2 - (yy - 8) * 0.18
        p.line([(cx - w_ + 0.2, yy), (cx + w_ - 0.6, yy + 0.5)], 0.75, blot=0, lift=0.5, col=(104, 72, 52))
    side = [((cx + 2.2, 9.4), (cx + 5.0, 9.8), (cx + 7.6 + wg, 13.0)), ((cx - 2.1, 12.0), (cx - 5.0, 12.4), (cx - 7.4 - wg, 15.8)),
            ((cx + 0.6, 15.8), (cx + 3.4, 16.6), (cx + 5.0 + wg * 0.6, 19.4))]
    for kk, (a0, b0, c0) in enumerate(side):
        gg = min(1.0, max(0.0, g * (1.15 if kk == 2 else 1)))
        pts = bz(a0, b0, c0, n=12)
        q = part(pts, 0, gg) if gg < 1 else pts
        if len(q) > 1:
            p.line(q, 0.95, blot=0.1, lift=0.5)
        if gg > 0.8:
            e = q[len(q) * 2 // 3]
            p.line([e, (e[0] + (0.8 if kk != 1 else -0.8), e[1] + 1.4)], 0.7, blot=0, lift=0.4)
    # two seed leaves at the crown
    for sg in (-1, 1):
        a = math.radians(-90 + sg * (40 + bob))
        tx, ty = cx + math.cos(a) * 4.6, 4.2 + math.sin(a) * 4.6
        nx, ny = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        mx, my = cx + math.cos(a) * 2.4, 4.2 + math.sin(a) * 2.4
        lf = bz((cx, 4.2), (mx + nx * 1.6, my + ny * 1.6), (tx, ty), n=8) + bz((tx, ty), (mx - nx * 1.6, my - ny * 1.6), (cx, 4.2), n=8)[1:]
        p.wash(lf, WASH['leaf'], pool=False, miss=0)
        p.line(lf, 0.95, blot=0)


def a_root():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(g=0.8, bob=-6))
        elif i == 1:
            out.append(dict(g=0.55, bob=-10, wig=-0.4))
        else:
            tt = (i - 2) / 12
            out.append(dict(g=0.55 + 0.45 * spring(tt, 2.0, 0.3) + 0.1 * ring(tt, 2.0, 0.3), wig=1.3 * ring(tt - 0.05, 2.4, 0.3),
                            bob=-10 + 10 * spring(tt, 1.8, 0.3)))
    return out


def d_mushroom(p, s):
    """A fat-capped toadstool on a stubby stem, a tuft of moss at its foot. s: sq (the whole squashed
    down), cy (the cap lifted), tilt (the cap's wobble, degrees), spores [(x, y, r)]."""
    cx, gy = 10.0, 18.2
    sq, lift, tl = s.get('sq', 1.0), s.get('cy', 0.0), s.get('tilt', 0.0)
    sx = 1 + (1 - sq) * 0.5
    st = gy - 6.6 * sq - lift                       # top of the stem (under the cap)
    sw = 2.5 * sx
    stem_l = bz((cx - sw * 0.92, gy + 0.2), (cx - sw * 1.18, gy - 3.4 * sq), (cx - sw * 0.8, st + 0.6), n=8)
    stem_r = bz((cx + sw * 0.8, st + 0.6), (cx + sw * 1.2, gy - 3.0 * sq), (cx + sw * 0.95, gy + 0.2), n=8)
    rim = st + 0.4
    cw, ch = 8.2 * sx, 6.8 * (sq ** 0.5) + max(0, lift) * 0.15
    dome = []
    for kk in range(19):
        a = math.pi * (1 - kk / 18)
        # a full, slightly flat-topped dome whose edge rolls under at the rim
        r = 1 - 0.1 * math.sin(a) ** 6
        dome.append((cx + math.cos(a) * cw * r, rim - (math.sin(a) ** 0.82) * ch))
    dome = [(cx - cw * 0.94, rim + 0.9)] + dome + [(cx + cw * 0.94, rim + 0.9)]
    under = bz((cx + cw * 0.94, rim + 0.9), (cx + 2, rim + 2.6), (cx - 2, rim + 2.6), (cx - cw * 0.94, rim + 0.9), n=12)
    dome = [rot(q, (cx, rim), tl) for q in dome]
    under = [rot(q, (cx, rim), tl) for q in under]
    spots = [(-4.2, -2.8, 1.3), (1.0, -4.8, 1.2), (4.6, -2.0, 1.0), (-0.9, -1.6, 0.7)]
    spots = [(rot((cx + u * sx, rim + v * (ch / 6.8)), (cx, rim), tl), r) for (u, v, r) in spots]
    mono = getattr(p, 'mono', False)
    # moss at the foot: a low cushion and a few blades
    moss = [((cx - 7.0, gy + 0.6), (cx - 5.4, gy - 1.8), (cx - 3.6, gy - 0.2)), ((cx - 4.6, gy + 0.7), (cx - 3.4, gy - 2.6), (cx - 2.0, gy - 0.4)),
            ((cx + 2.4, gy + 0.6), (cx + 4.2, gy - 2.2), (cx + 5.4, gy - 0.2)), ((cx + 4.6, gy + 0.7), (cx + 6.2, gy - 1.6), (cx + 7.4, gy + 0.2))]
    if not mono:
        p.wash(stem_l + stem_r, (232, 220, 192), miss=0.2)
        p.wash(dome + under[1:], (182, 74, 52), miss=0.08)
        for (q, r) in spots:
            p.wash(arc(q[0], q[1], r + 0.35, r * 0.9 + 0.3, 0, 360, 10), (246, 236, 212), pool=False, miss=0, reg=(0, 0))
        p.wash([(cx - 7.4, gy + 1.0), (cx - 5.2, gy - 1.6), (cx - 2.6, gy - 0.8), (cx + 2.6, gy - 0.8), (cx + 5.6, gy - 1.6), (cx + 7.6, gy + 1.0)], WASH['leaf'], pool=False, miss=0.2)
    else:
        # in one ink: a round solid cap, a gap of cloth under it, a straight solid stem, one bare spot
        # (one only: two holes in the cap read as a face), and two tufts of moss standing apart
        mdome = []
        for kk in range(19):
            a_ = math.pi * (1 - kk / 18)
            mdome.append((cx + math.cos(a_) * cw * 0.98, rim + 0.4 - (math.sin(a_) ** 0.7) * ch * 1.12))
        mdome = [rot(q, (cx, rim), tl) for q in mdome]
        p.fill(mdome)
        for (u, v, r) in ((-4.6, -2.0, 1.25), (0.8, -5.0, 1.15), (4.8, -2.6, 1.1)):
            q0 = rot((cx + u * sx, rim + v * (ch / 6.8)), (cx, rim), tl)
            p.erase(arc(q0[0], q0[1], r, r * 0.9, 0, 360, 10))
        p.erase([rot(q, (cx, rim), tl) for q in [(cx - cw - 1, rim + 0.4), (cx + cw + 1, rim + 0.4), (cx + cw + 1, rim + 1.8), (cx - cw - 1, rim + 1.8)]])
        p.fill([(cx - sw * 0.85, rim + 1.8), (cx + sw * 0.85, rim + 1.8), (cx + sw * 0.95, gy + 0.6), (cx - sw * 0.95, gy + 0.6)])
        for sg in (-1, 1):
            bx = cx + sg * 6.2
            p.line([(bx - 1.6, gy + 0.6), (bx - 0.6, gy - 1.8), (bx + 0.2, gy + 0.4), (bx + 1.0, gy - 1.4), (bx + 1.8, gy + 0.6)], 0.95, blot=0, lift=0.2)
    if not mono:
        p.line(dome, 1.45)
    else:
        for (x, y, r) in s.get('spores', []):
            p.dot((x, y), r * 1.3)
        return
    p.line(under, 1.0, blot=0.1, lift=0.2)
    # the gills, fanning from the stem into the cap's underside
    for u in (-0.62, -0.3, 0.3, 0.62):
        a0 = rot((cx + u * 2.2, rim + 1.6), (cx, rim), tl)
        a1 = rot((cx + u * cw * 0.86, rim + 0.9 + 0.6 * (1 - abs(u))), (cx, rim), tl)
        p.line([a0, a1], 0.7, blot=0, lift=0.3, col=None if mono else (120, 70, 56))
    p.line(stem_l, 1.2, blot=0.1)
    p.line(stem_r, 1.05, blot=0.05)
    for kk, (a0, b0, c0) in enumerate(moss):
        p.line(bz(a0, b0, c0, n=8), 0.95, blot=0, lift=0.4, col=None if mono else (60, 84, 40))
    p.line([(cx - 7.6, gy + 1.0), (cx + 7.8, gy + 1.0)], 0.9, blot=0, lift=0.3, col=None if mono else (96, 74, 54))
    for (x, y, r) in s.get('spores', []):
        p.dot((x, y), r + 0.1, col=(176, 140, 84))


def a_mushroom():
    """The cap squashes down, pops up past its height, breathes out a few spores, wobbles and settles."""
    out = []
    keys = [dict(sq=0.9), dict(sq=0.76), dict(sq=0.7), dict(sq=1.12, cy=1.6), dict(sq=1.1, cy=1.2, tilt=-7),
            dict(sq=0.98, tilt=6), dict(sq=1.02, tilt=-4), dict(sq=0.99, tilt=2.5), dict(sq=1.0, tilt=-1.2),
            dict(sq=1.0, tilt=0.5), dict(), dict()]
    # spores: puffed from under the cap's rim at the top of the pop, drifting up and out and thinning
    seeds = [(-3.2, -1.1, -1.5, 0.55), (2.8, -1.3, 1.3, 0.5), (0.2, -1.6, -0.2, 0.5), (-5.6, -0.7, -1.8, 0.45), (5.2, -0.9, 1.6, 0.45)]
    for i, k in enumerate(keys):
        sp = []
        if i >= 3:
            f = i - 3
            for j, (x0, vy, vx, r) in enumerate(seeds):
                if f < (6 if j < 3 else 4):
                    sp.append((10 + x0 + vx * f * 0.8, 9.6 + vy * f * 1.5 + 0.12 * f * f, r if f < 3 else r * 0.8))
        k = dict(k)
        k['spores'] = sp
        out.append(k)
    return out


def d_cup(p, s):
    cx, top = 10, 8.2 + s.get('y', 0)
    rw = 7.4 * s.get('sx', 1)
    body = bz((cx - rw, top), (cx - rw + 0.4, top + 7.2), (cx - 2.6, top + 8.8), n=12) + [(cx + 2.6, top + 8.8)] + \
        bz((cx + 2.6, top + 8.8), (cx + rw - 0.4, top + 7.2), (cx + rw, top), n=12)
    rim = arc(cx, top, rw, 1.7, 0, 360, 26)
    p.wash(body + rim[13:], WASH['cup'])
    tl = s.get('tilt', 0)
    surf = arc(cx, top + 0.9, rw - 1.4, 0.9, 200, 340, 12, tilt=tl * 6)
    tea = arc(cx, top + 0.6, rw - 1.2, 1.0, 0, 360, 18, tilt=tl * 6)
    p.wash(tea, WASH['tea'], pool=False, miss=0, reg=(0, 0))
    p.line(rim, 1.2, blot=0.15)
    p.line(body, 1.45)
    p.line(surf, 0.9, col=(110, 80, 40), blot=0, lift=0.2)
    foot = [(cx - 3.0, top + 9.4), (cx + 3.2, top + 9.4)]
    p.line(foot, 1.1, blot=0)
    for (x, y) in s.get('drops', []):
        p.dot((x, y), 0.6, col=(140, 100, 40))
    st = s.get('steam')
    if st:
        u0, u1, dy = st
        curl = bz((cx + 0.6, top - 1.4), (cx - 2.8, top - 3.6), (cx + 2.4, top - 5.4), (cx - 0.4, top - 8.2), n=16)
        curl = [(x + 0.3 * dy, y - dy) for (x, y) in curl]
        q = part(curl, u0, u1)
        if len(q) > 1:
            p.line(q, 0.95, col=(120, 104, 96), blot=0, lift=0.4)


def a_cup():
    out = []
    for i in range(12):
        t = i / 12
        if i == 0:
            out.append(dict(y=0.5, sx=1.04, tilt=-0.4))
            continue
        tilt = 1.3 * ring(t - 0.04, 2.0, 0.22)
        dr = []
        if 3 <= i <= 5:
            f = i - 3
            dr = [(10 + 3.6 + 0.5 * f, 6.6 - 2.0 * f + 0.9 * f * f)]
        steam = None
        if i >= 3:
            f = (i - 3) / 8
            steam = (max(0, (f - 0.55) * 2.0), min(1, f * 2.2), f * 3.0)
            if steam[0] >= 0.98:
                steam = None
        out.append(dict(tilt=tilt, drops=dr, steam=steam, y=-0.4 * ring(t, 2.4, 0.5)))
    return out


def d_quill(p, s):
    nx, ny = 3.0 + s.get('x', 0), 17.0 + s.get('y', 0)
    bend = s.get('bend', 0)
    tip = (nx, ny)
    end = (nx + 13.0 + s.get('tx', 0), ny - 15.0 + s.get('ty', 0))
    shaft = bz((nx + 1.6, ny - 1.8), ((tip[0] + end[0]) / 2 + bend, (tip[1] + end[1]) / 2 + bend * 0.6), end, n=18)
    # one vane broad, one narrow, as a flight feather's are
    vane_a = bz((nx + 3.2, ny - 3.6), (nx + 2.6 + bend * 0.5, ny - 12.6), end, n=16)
    vane_b = bz((nx + 3.6, ny - 3.2), (nx + 10.4 + bend * 0.5, ny - 7.4), end, n=16)
    p.wash(vane_a + vane_b[::-1], WASH['quill'])
    p.line(vane_a, 1.15)
    p.line(vane_b, 1.0, blot=0.1)
    p.line(shaft, 0.9, blot=0.1, lift=0.4)
    for u in (0.35, 0.5, 0.65, 0.8):
        q = vane_a[int(u * (len(vane_a) - 1))]
        sh = shaft[int(u * (len(shaft) - 1))]
        p.line([((q[0] + sh[0] * 2) / 3, (q[1] + sh[1] * 2) / 3), (q[0] + 0.3, q[1] + 0.6)], 0.7, blot=0, lift=0.3)
    q = vane_b[int(0.55 * (len(vane_b) - 1))]
    p.line([q, (q[0] - 1.0, q[1] - 0.2)], 0.75, blot=0, lift=0)
    # the cut nib
    p.line([(nx + 2.4, ny - 2.6), tip], 1.3, blot=0, col=(60, 44, 36))
    p.dot(tip, 0.5)
    w = s.get('write')
    if w:
        u1, fade = w
        stroke = [(1.6 + x, 20.4 + 0.9 * math.sin(x * 1.3)) for x in np.linspace(0, 9.5, 24)]
        q = part(stroke, 0, u1)
        if len(q) > 1:
            p.line(q, 1.1 - 0.25 * fade, col=INK if fade < 0.5 else (126, 102, 84), blot=0.2, lift=0.2)


def a_quill():
    out = []
    path = [(1.6 + x - 3.0, 20.4 + 0.9 * math.sin(x * 1.3) - 17.0) for x in np.linspace(0, 9.5, 24)]
    for i in range(12):
        if i == 0:
            out.append(dict(x=0.6, y=-1.4, tx=0.4))
        elif i == 1:
            out.append(dict(x=0.8, y=-2.8, tx=0.8, ty=0.4))
        elif i == 2:
            out.append(dict(x=-1.4, y=path[0][1] + 0.6, bend=1.0, write=(0.02, 0)))
        elif i <= 7:
            u = (i - 2) / 5
            q = path[min(len(path) - 1, int(u * (len(path) - 1)))]
            out.append(dict(x=q[0], y=q[1], bend=0.5 * math.sin(u * 7), write=(u, 0), tx=0.4 * math.sin(u * 9)))
        else:
            f = (i - 7) / 4
            out.append(dict(x=lerp(path[-1][0], 0, ease(f)), y=lerp(path[-1][1], 0, ease(f)) - 2.0 * math.sin(f * math.pi), write=(1.0, min(1, f * 1.6))))
    return out


def d_seal(p, s):
    cx, cy = 10, 11 + s.get('y', 0)
    sx, sy = s.get('sx', 1), s.get('sy', 1)
    r = 6.4
    n = 26
    pts = []
    for kk in range(n):
        a = kk / n * 2 * math.pi
        bump = 0.45 * math.sin(a * 5 + 0.7) + 0.3 * math.sin(a * 3 + 2.0) + s.get('splat', 0) * (0.7 * max(0, math.sin(a * 7 + 1.3)))
        pts.append((cx + (r + bump) * math.cos(a) * sx, cy + (r + bump) * math.sin(a) * sy))
    lift = s.get('lift', 0)
    if lift > 0:
        sw = 6.8 * sx - lift * 0.4
        p.line([(cx - sw, 18.6), (cx + sw, 18.6)], 1.0, col=(132, 106, 84), blot=0, lift=0.2)
    p.wash(pts, WASH['seal'], reg=(0, 0), miss=0.0)
    p.line(pts + [pts[0], pts[1]], 1.15, col=(92, 18, 22), blot=0.1)
    # the impression: a pressed ring (shadowed below, lit above) round a single blossom
    ir = [(cx + 3.7 * math.cos(a) * sx, cy + 3.7 * math.sin(a) * sy) for a in np.linspace(math.radians(10), math.radians(170), 10)]
    p.line(ir, 0.85, col=(118, 26, 28), blot=0, lift=0.2, layer=False)
    il = [(cx + 3.7 * math.cos(a) * sx, cy + 3.7 * math.sin(a) * sy) for a in np.linspace(math.radians(190), math.radians(350), 10)]
    p.line(il, 0.85, col=(222, 104, 84), blot=0, lift=0.2, layer=False)
    p.dot((cx, cy), 0.95, col=(124, 28, 28))
    p.dot((cx - 4.4 * sx, cy - 3.6 * sy), 0.5, col=(240, 150, 120))


def a_seal():
    keys = [dict(y=-1.5, sx=0.94, sy=0.94, lift=2), dict(y=-4.0, sx=0.86, sy=0.86, lift=5), dict(y=-1.6, sx=0.9, sy=1.06, lift=2),
            dict(y=1.0, sx=1.24, sy=0.8, splat=1.0), dict(y=-0.4, sx=0.95, sy=1.05, splat=0.6), dict(y=0.2, sx=1.06, sy=0.96, splat=0.4),
            dict(sx=0.99, sy=1.01, splat=0.2), dict(sx=1.0, sy=1.0, splat=0.1), dict(), dict()]
    return keys


def d_ring(p, s):
    cx, cy = 9, 9
    u = s.get('u', 1.0)
    full = arc(cx, cy, 6.2, 5.9, -100, 266, 40)
    q = part(full, 0, u)
    if len(q) > 1:
        p.line(q, 1.3, blot=0.35)
    elif u > 0:
        p.dot(full[0], 0.8)


def a_ring():
    return [dict(u=v) for v in (0.01, 0.08, 0.22, 0.42, 0.62, 0.8, 0.93, 1.0, 1.0, 1.0)]


def d_plus(p, s):
    hu, vu = s.get('h', 1), s.get('v', 1)
    hl = [(2.0, 7.3), (12.0, 6.7)]
    vl = [(6.6, 2.0), (7.3, 12.0)]
    if hu > 0:
        q = part(hl, 0, hu)
        if len(q) > 1:
            p.line(q, 1.35, blot=0.35)
        else:
            p.dot(hl[0], 0.8)
    if vu > 0:
        q = part(vl, 0, vu)
        if len(q) > 1:
            p.line(q, 1.35, blot=0.35)
        else:
            p.dot(vl[0], 0.8)


def a_plus():
    return [dict(h=0.01, v=0), dict(h=0.05, v=0), dict(h=0.45, v=0), dict(h=0.9, v=0), dict(h=1, v=0), dict(h=1, v=0.4),
            dict(h=1, v=0.85), dict(h=1, v=1)]


def d_arrow(p, s):
    su, hu = s.get('s', 1), s.get('hd', 1)
    shaft = bz((1.2, 7.8), (6.0, 6.2), (13.8, 7.0), n=14)
    q = part(shaft, 0, su)
    if len(q) > 1:
        p.line(q, 1.35, blot=0.3)
    elif su > 0:
        p.dot(shaft[0], 0.8)
    tip = (13.8 + s.get('dx', 0), 7.0)
    if hu > 0:
        a = part([tip, (10.2, 3.6)], 0, min(1, hu * 2))
        if len(a) > 1:
            p.line(a, 1.25, blot=0.1)
    if hu > 0.5:
        b = part([tip, (10.6, 10.8)], 0, min(1, (hu - 0.5) * 2))
        if len(b) > 1:
            p.line(b, 1.25, blot=0.1)


def a_arrow():
    return [dict(s=0.01, hd=0), dict(s=0.12, hd=0), dict(s=0.4, hd=0), dict(s=0.75, hd=0), dict(s=1, hd=0, dx=0.6),
            dict(s=1, hd=0.5, dx=0.8), dict(s=1, hd=1, dx=0.4), dict(s=1, hd=1, dx=-0.2), dict(s=1, hd=1)]


# name: (draw, action, canvas W, H, design origin, fps)
ICONS = {
    'flame': (d_flame, a_flame, 22, 24, (0, 0), 12),
    'drop': (d_drop, a_drop, 20, 24, (0, 0), 12),
    'moon': (d_moon, a_moon, 22, 22, (1, 0), 11),
    'sun': (d_sun, a_sun, 22, 22, (0, 0), 12),
    'stone': (d_stone, a_stone, 22, 20, (0, 0), 12),
    'clock': (d_clock, a_clock, 22, 22, (0, 0), 12),
    'thermo': (d_thermo, a_thermo, 16, 22, (0, 0), 11),
    'leaf': (d_leaf, a_leaf, 20, 21, (0, 0), 12),
    'blossom': (d_blossom, a_blossom, 20, 20, (0, 0), 12),
    'mushroom': (d_mushroom, a_mushroom, 20, 21, (0, 0), 12),
    'cup': (d_cup, a_cup, 20, 20, (0, 0), 11),
    'quill': (d_quill, a_quill, 21, 22, (0, 0), 12),
    'seal': (d_seal, a_seal, 20, 21, (0, 0), 12),
    'ring': (d_ring, a_ring, 18, 18, (0, 0), 12),
    'plus': (d_plus, a_plus, 14, 14, (0, 0), 12),
    'arrow': (d_arrow, a_arrow, 16, 14, (0, 0), 12),
}
REST_FPS = 5


def frames(name, k=1.0, W=None, H=None, ink=INK, light=None, seed=0, washes=True, o=None):
    d, act, W0, H0, org, fps = ICONS[name]
    W, H = W or W0, H or H0
    o = o if o is not None else (org[0] * k, org[1] * k)
    base = sum(map(ord, name)) * 97 + seed
    reg = [(1, 0), (0, 1), (1, 1), (-1, 0)][base % 4]
    out = []
    poses = [{}] * 3 + act()
    for i, s in enumerate(poses):
        p = Pen(W, H, base + i * 7919, k=k, o=o, ink=ink, light=light, jit=0.26, reg=reg, wscale=0.82 * max(0.95, k))
        if not washes:
            p.wash = lambda *a, **kw: None
            p.mono = True
        rest = dict(s)
        d(p, rest)
        out.append(p.render())
    return out, fps


def strip(name, **kw):
    fr, fps = frames(name, **kw)
    W, H = fr[0].shape[1], fr[0].shape[0]
    a = np.concatenate(fr, 1)
    return a, {'w': W, 'h': H, 'rest': 3, 'frames': len(fr) - 3, 'fps': fps, 'rest_fps': REST_FPS}


def tab_strip(name, ramp):
    """The section's emblem drawn on its cloth tab in cream ink, with a darker shadow of the cloth."""
    cream, cream_l = P.C('parch', 7), P.C('parch', 5)
    fr, fps = frames(name, k=0.74, W=16, H=16, ink=cream, light=cream_l, washes=False, o=(0.4, 0.2))
    shade = tuple(int(v) for v in P.R(ramp)[0])
    out = []
    for f in fr:
        m = f[..., 3] > 0
        sh = P.shift(m, 1, 1) & ~m
        g = f.copy()
        g[sh, :3] = shade
        g[sh, 3] = 255
        out.append(g)
    return np.concatenate(out, 1), {'w': 16, 'h': 16, 'rest': 3, 'frames': len(fr) - 3, 'fps': fps, 'rest_fps': REST_FPS}


# ------------------------------------------------------------------------------------ the cursor
def d_cursor(p, s):
    """A goose quill held to write: the nib's point is the hot spot (0, 0)."""
    fl, dy = s.get('flex', 0), s.get('y', 0)
    tip = (0.5, 0.5)
    end = (14.6, 20.6 + dy)
    shaft = bz((2.2, 2.2), (7.6 + fl, 8.6 + dy * 0.4 - fl * 0.5), end, n=20)
    # the broad vane on the outer side, the narrow one hugging the shaft
    va = bz((5.6, 6.6), (2.8 - fl * 0.3, 15.0 + dy), (11.6, 20.0 + dy), n=16)
    vb = bz((6.0, 5.6), (12.4 + fl * 0.3, 9.4 + dy * 0.5), (14.0, 17.4 + dy), n=14)
    p.wash(va + [end] + vb[::-1], (238, 230, 210), reg=(0, 0), miss=0.0, pool=False)
    p.line(va, 1.05)
    p.line(vb, 0.95, blot=0.1)
    p.line(shaft, 1.0, blot=0, lift=0.2, col=(92, 70, 56))
    for u in (0.3, 0.5, 0.7, 0.86):
        q, r = va[int(u * 15)], shaft[int((0.28 + u * 0.62) * 19)]
        p.line([((q[0] + r[0] * 2) / 3, (q[1] + r[1] * 2) / 3), q], 0.7, blot=0, lift=0.3, col=(150, 130, 112))
    # the brass nib, slit to its point
    nib = [tip, (4.4, 2.0), (5.8, 5.6), (2.0, 4.4)]
    p.wash(nib, (206, 160, 72), reg=(0, 0), miss=0, pool=False)
    p.line([tip, (4.4, 2.0), (5.8, 5.6)], 0.9, col=(70, 46, 30), blot=0, lift=0)
    p.line([tip, (2.0, 4.4), (5.8, 5.6)], 0.9, col=(70, 46, 30), blot=0, lift=0)
    p.line([(0.6, 0.6), (3.0, 3.0)], 0.75, blot=0, lift=0)


def cursor_strip():
    poses = [{}] * 3 + [dict(flex=0.6, y=0.6), dict(flex=1.4, y=1.2), dict(flex=0.9, y=0.4), dict(flex=-0.4, y=-0.6), dict(flex=0.2, y=0.2), dict()]
    out = []
    for i, s in enumerate(poses):
        p = Pen(16, 22, 4242 + i * 31, jit=0.18, reg=(0, 0), wscale=0.9)
        d_cursor(p, s)
        a = p.render()
        # a pale rim so it reads on the dark desk as on the page
        m = a[..., 3] > 0
        rim = P.dilate(m, 1, diag=False) & ~m
        a[rim, :3] = (238, 226, 196)
        a[rim, 3] = 255
        a[0:2, 0:2] = 0
        a[0, 0] = (34, 24, 32, 255)
        out.append(a)
    return np.concatenate(out, 1), {'w': 16, 'h': 22, 'rest': 3, 'frames': len(poses) - 3, 'fps': 14, 'rest_fps': 4, 'hot': [0, 0]}


def export(out_dir, sections=()):
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith('.png'):
            os.remove(os.path.join(out_dir, f))
    meta = {}
    for name in ICONS:
        a, m = strip(name)
        Image.fromarray(a, 'RGBA').save(os.path.join(out_dir, name + '.png'))
        meta[name] = m
    for sec in sections:
        a, m = tab_strip(sec['icon'], sec['cloth'])
        Image.fromarray(a, 'RGBA').save(os.path.join(out_dir, 'tab_' + sec['id'] + '.png'))
        meta['tab_' + sec['id']] = m
    a, m = cursor_strip()
    Image.fromarray(a, 'RGBA').save(os.path.join(out_dir, 'cursor.png'))
    meta['cursor'] = m
    with open(os.path.join(out_dir, 'icons.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    return meta


if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/icons'
    export(out)
