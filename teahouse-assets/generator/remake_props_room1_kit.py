"""Drawing kit for the remade cook-room props (remake_props_room1*.py).

Same pixel density as the pack: every prop keeps its old size and spot, but is
drawn again with bolder forms, real volume and hand-placed detail. Everything
here works in palette names (pixel.PAL) and steps colours along their ramps, so
every pixel stays a palette colour.

  lathe()        a turned body (jar, pot, kettle, bucket) lit as a cylinder of
                 varying radius; returns a Surf with u/t/light per pixel so
                 texture can be laid on the curved surface
  tube()         a round rod between points (pestles, bails, poles, handles)
  rope()         a twisted rope: a tube with fibre twists
  bevel_box()    a board face with lit and shaded bevels
  plank()        a board with real grain (woodgrain.levels)
  nail(), rivet(), chip(), scratch(), stain_ring()
  finish()       despeckle + selective outline (ash_palette.selout)
  compose()      the final sprite: art at its old offset, with a contact /
                 drop shadow baked in (semi-transparent, like the pack)
"""
import math
import random
import numpy as np
import pixel
from pixel import Canvas, PAL, RAMPS, LOOKUP, step
import ash_palette as AP
import woodgrain as WG
from shapes import cobweb                             # noqa: F401  (re-exported)

LIGHT = np.array([-0.52, -0.70, 0.50])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0.0, 0.0, 1.0])
HALF = HALF / np.linalg.norm(HALF)
SHADOW = (24, 12, 22)
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def rgb(c):
    if isinstance(c, str):
        return PAL[c]
    return tuple(int(v) for v in c[:3])


def tones(name, lo=0, hi=None):
    n = len(RAMPS[name])
    hi = n if hi is None else hi
    return [f'{name}{i}' for i in range(lo, hi)]


def T(name, i):
    """Palette name of tone i of a ramp, clamped."""
    n = len(RAMPS[name])
    return f'{name}{max(0, min(n - 1, int(i)))}'


# ---------------------------------------------------------------- pixel access
def px(cv, x, y, c):
    cv.px(int(round(x)), int(round(y)), c)


def put(cv, m, c, ox=0, oy=0):
    """Fill mask m (h x w bool) with colour c at (ox, oy)."""
    ys, xs = np.nonzero(m)
    ys, xs = ys + oy, xs + ox
    ok = (ys >= 0) & (ys < cv.h) & (xs >= 0) & (xs < cv.w)
    if c is None:
        cv.a[ys[ok], xs[ok]] = 0
        return
    r, g, b = rgb(c)
    cv.a[ys[ok], xs[ok]] = (r, g, b, 255)


def put_idx(cv, m, idx, ramp, ox=0, oy=0):
    """Fill mask m with ramp[idx] (idx: int array like m)."""
    pal = np.array([rgb(c) for c in ramp], np.uint8)
    ys, xs = np.nonzero(m)
    ii = np.clip(idx[ys, xs], 0, len(ramp) - 1)
    ys2, xs2 = ys + oy, xs + ox
    ok = (ys2 >= 0) & (ys2 < cv.h) & (xs2 >= 0) & (xs2 < cv.w)
    cv.a[ys2[ok], xs2[ok], :3] = pal[ii[ok]]
    cv.a[ys2[ok], xs2[ok], 3] = 255


def sh(cv, x, y, n, only=None):
    """Step the pixel at (x, y) n tones along its own ramp."""
    cv.shift(int(round(x)), int(round(y)), n, only)


def sh_mask(cv, m, n, ox=0, oy=0, only=None):
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        cv.shift(x + ox, y + oy, n, only)


def ramp_name(c):
    hit = LOOKUP.get(rgb(c))
    return hit[0] if hit else None


def get_name(cv, x, y):
    p = cv.get(x, y)
    if not p[3]:
        return None
    hit = LOOKUP.get(p[:3])
    return f'{hit[0]}{hit[1]}' if hit else None


def opaque(cv):
    return cv.a[..., 3] > 0


def ell(w, h, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def poly(w, h, pts):
    c = Canvas(w, h)
    c.poly([(int(round(x)), int(round(y))) for x, y in pts], 'white')
    return c.a[..., 3] > 0


def quant(v, n, lo=0.18, hi=1.05, cuts=None):
    if cuts is None:
        cuts = [lo + (hi - lo) * (i + 1) / n for i in range(n - 1)]
    idx = np.zeros(np.shape(v), int)
    for c in cuts:
        idx += (np.asarray(v) > c).astype(int)
    return idx


# ---------------------------------------------------------------- turned bodies
class Surf:
    """Per-pixel record of a curved surface painted onto a canvas."""
    def __init__(self, h, w):
        self.m = np.zeros((h, w), bool)
        self.u = np.zeros((h, w))          # -1 (left rim) .. 1 (right rim)
        self.t = np.zeros((h, w))          # 0 top .. 1 bottom of the body
        self.v = np.zeros((h, w))          # light value
        self.rows = {}                     # y -> (xl, xr, cx)

    def at(self, u, t):
        """Screen point of surface coords (u, t) (nearest row)."""
        ys = sorted(self.rows)
        y = ys[0] + int(round(t * (ys[-1] - ys[0])))
        xl, xr, cx = self.rows.get(y, self.rows[ys[0]])
        return cx + u * (xr - xl) / 2, y


def _cuts(n, cuts):
    return cuts if cuts is not None else [(i + 1) / n for i in range(n - 1)]


def lathe(cv, cx, y0, h, prof, ramp, amb=0.0, refl=0.14, spec=0.0, spec_col=None, spec_pow=22,
          cuts=None, wob=0.0, seed=0, dither=0.0, ao_bottom=0.0, mask=None, vy=1.0):
    """Paint a turned body centred on cx, rows y0..y0+h-1. prof(t) -> half width.
    Light from the upper left; a bounce of reflected light on the far right rim;
    a glint where the surface mirrors the light (spec > 0). The light value runs
    0..1 (amb lifts the dark side); cuts split it into the ramp's tones; vy scales
    how much the slope of the profile turns the surface to / from the light.
    Returns a Surf."""
    n = len(ramp)
    cuts = _cuts(n, cuts)
    S = Surf(cv.h, cv.w)
    ph = seed * 1.7
    for j in range(h):
        y = y0 + j
        t = j / max(1, h - 1)
        hw = prof(t)
        if hw <= 0.25:
            continue
        dt = 1.0 / max(1, h - 1)
        slope = (prof(min(1, t + dt)) - prof(max(0, t - dt))) / 2.0
        wl = wob * math.sin(t * 6.1 + ph) if hw > 3 else 0
        wr = wob * math.sin(t * 4.3 + ph * 1.9) if hw > 3 else 0
        xl, xr = cx - hw - wl, cx + hw + wr
        ccx, chw = (xl + xr) / 2, max(0.5, (xr - xl) / 2)
        S.rows[y] = (xl, xr, ccx)
        for x in range(int(round(xl)), int(round(xr))):
            if not (0 <= x < cv.w and 0 <= y < cv.h):
                continue
            if mask is not None and not mask[y, x]:
                continue
            u = max(-0.999, min(0.999, (x + 0.5 - ccx) / chw))
            nz = math.sqrt(1 - u * u)
            nrm = np.array([u, -slope * nz * vy, nz])
            nrm /= np.linalg.norm(nrm)
            v = amb + (1 - amb) * max(0.0, float(nrm @ LIGHT))
            if u > 0.62:
                v += refl * (u - 0.62) / 0.38            # reflected light on the shadow rim
            if ao_bottom:
                v -= ao_bottom * max(0.0, t - 0.7) / 0.3
            if dither:
                v += BAYER4[y % 4, x % 4] * dither
            i = sum(1 for c in cuts if v > c)
            c = ramp[min(n - 1, i)]
            if spec and float(nrm @ HALF) ** spec_pow > 1 - spec:
                c = spec_col or ramp[-1]
            cv.px(x, y, c)
            S.m[y, x] = True
            S.u[y, x] = u
            S.t[y, x] = t
            S.v[y, x] = v
    return S


def shade_mask(cv, m, ramp, hf=None, R=None, profile='round', amb=0.0, cuts=None, spec=0.0,
               spec_col=None, spec_pow=24, dither=0.0, ox=0, oy=0, tilt=(0.0, 0.0)):
    """Shade an arbitrary silhouette as a pillow (shade.height) or a given
    height field. tilt adds a constant slope (dx, dy) to the normals."""
    import shade as SH
    hfield = SH.height(m, R, profile) if hf is None else hf
    gy, gx = np.gradient(hfield)
    nrm = np.dstack([-gx + tilt[0], -gy + tilt[1], np.ones_like(hfield)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    v = amb + (1 - amb) * np.clip(nrm @ LIGHT, 0, 1)
    if dither:
        hh, ww = m.shape
        yy, xx = np.mgrid[0:hh, 0:ww]
        v = v + BAYER4[(yy + oy) % 4, (xx + ox) % 4] * dither
    n = len(ramp)
    idx = quant(v, n, cuts=_cuts(n, cuts))
    if spec:
        s = np.clip(nrm @ HALF, 0, 1) ** spec_pow
        ramp = list(ramp) + [spec_col or ramp[-1]]
        idx = np.where(s > 1 - spec, n, idx)
    put_idx(cv, m, idx, ramp, ox, oy)
    return v


# ---------------------------------------------------------------- rods, ropes
def tube(cv, pts, r, ramp, amb=0.0, refl=0.1, spec=0.0, spec_col=None, cap=True, tex=None,
         r_end=None, cuts=None):
    """A round rod along the polyline pts with radius r (tapering to r_end).
    tex(s, u, idx) -> idx adds texture (s: length along, u: -1..1 across)."""
    pts = [(float(x), float(y)) for x, y in pts]
    segs = []
    total = 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        segs.append((x0, y0, x1, y1, L, total))
        total += L
    r_end = r if r_end is None else r_end
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    rm = max(r, r_end) + 1
    X0, X1 = int(math.floor(min(xs) - rm)), int(math.ceil(max(xs) + rm))
    Y0, Y1 = int(math.floor(min(ys) - rm)), int(math.ceil(max(ys) + rm))
    n = len(ramp)
    cuts = _cuts(n, cuts)
    for y in range(max(0, Y0), min(cv.h, Y1 + 1)):
        for x in range(max(0, X0), min(cv.w, X1 + 1)):
            best = None
            for (x0, y0, x1, y1, L, s0) in segs:
                if L < 1e-6:
                    continue
                dx, dy = (x1 - x0) / L, (y1 - y0) / L
                qx, qy = x + 0.5 - x0, y + 0.5 - y0
                a = qx * dx + qy * dy
                if not cap and ((a < 0 and s0 == 0) or (a > L and s0 + L >= total - 1e-6)):
                    continue
                a = max(0.0, min(L, a))
                ex, ey = qx - a * dx, qy - a * dy
                d = math.hypot(ex, ey)
                s = s0 + a
                rr = r + (r_end - r) * (s / max(1e-6, total))
                if d <= rr and (best is None or d / rr < best[0]):
                    side = (-dy * ex + dx * ey)                 # signed, across
                    best = (d / rr, s, side / rr, -dy, dx)
            if best is None:
                continue
            _, s, u, nx, ny = best
            u = max(-0.999, min(0.999, u))
            nz = math.sqrt(1 - u * u)
            nrm = np.array([nx * u, ny * u, nz])
            v = amb + (1 - amb) * max(0.0, float(nrm @ LIGHT))
            # reflected light on the rim facing away from the light
            if float(np.array([nx * u, ny * u]) @ LIGHT[:2]) < -0.55:
                v += refl
            i = sum(1 for c in cuts if v > c)
            if tex is not None:
                i = tex(s, u, i, x, y)
                if i is None:
                    continue
            c = ramp[max(0, min(n - 1, i))]
            if spec and float(nrm @ HALF) ** 20 > 1 - spec:
                c = spec_col or ramp[-1]
            cv.px(x, y, c)
    return total


def rope(cv, pts, r, ramp, twist=2.6, fray=None, rng=None):
    """Twisted rope: tube shading plus strand grooves running round it."""
    def tex(s, u, i, x, y):
        ph = (s + u * r * 1.6) / twist
        f = ph - math.floor(ph)
        if f < 0.28:
            return i - 1                      # the groove between strands
        if f > 0.78 and u < 0.2:
            return i + 1                      # the crest of a strand catches light
        return i
    tube(cv, pts, r, ramp, tex=tex, refl=0.05, amb=0.2, cuts=[0.22, 0.42, 0.6, 0.76][:len(ramp) - 1])


def smooth_path(pts, n=12):
    """Catmull-Rom through pts."""
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-2])
    return out


def stroke(cv, pts, c, close=False):
    """Pixel-perfect polyline (no doubled corners)."""
    pp = list(pts) + ([pts[0]] if close else [])
    done = []
    for (x0, y0), (x1, y1) in zip(pp[:-1], pp[1:]):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            if not done or done[-1] != (x0, y0):
                done.append((x0, y0))
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
    # remove L-corners (keep lines one pixel wide)
    keep = []
    for i, p in enumerate(done):
        if 0 < i < len(done) - 1:
            a, b = done[i - 1], done[i + 1]
            if abs(a[0] - b[0]) == 1 and abs(a[1] - b[1]) == 1 and (p[0] == a[0] or p[0] == b[0]):
                continue
        keep.append(p)
    for (x, y) in keep:
        if callable(c):
            cc = c(x, y)
            if cc is not None:
                cv.px(x, y, cc)
        else:
            cv.px(x, y, c)
    return keep


# ---------------------------------------------------------------- wood
def plank(cv, x, y, w, h, ramp='wood', base=3, seed=1.0, along='h', ring=2.6, contrast=1.0, knots=True,
          mask=None):
    """A board with grain from woodgrain.levels (tone offsets on ramp[base])."""
    if w <= 0 or h <= 0:
        return
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    if along == 'h':
        lv = WG.levels(xx + seed * 37.0, yy, seed, h, ring, knots and w > 20, contrast)
    else:
        lv = WG.levels(yy + seed * 37.0, xx, seed, w, ring, knots and h > 20, contrast)
    WG.paint(cv, x, y, lv, ramp, base, mask)


def bevel(cv, x, y, w, h, ramp, base, lit=1, dark=-1, top=True, left=True, bottom=True, right=True):
    """Lit top/left edge, shaded bottom/right edge of a face."""
    if top:
        cv.hline(x, x + w - 1, y, T(ramp, base + lit))
    if left:
        cv.vline(x, y, y + h - 1, T(ramp, base + lit))
    if bottom:
        cv.hline(x, x + w - 1, y + h - 1, T(ramp, base + dark))
    if right:
        cv.vline(x + w - 1, y, y + h - 1, T(ramp, base + dark))


def nail(cv, x, y, rust=False):
    """A forged nail head: 2x2 with a glint and a dark lower edge."""
    cv.px(x, y, 'stone3')
    cv.px(x + 1, y, 'stone2')
    cv.px(x, y + 1, 'stone1')
    cv.px(x + 1, y + 1, 'stone0')
    if rust:
        cv.px(x + 1, y + 2, 'copper1')


def rivet(cv, x, y, base='copper', hi=4):
    cv.px(x, y, T(base, hi))
    cv.px(x + 1, y + 1, T(base, 0))
    cv.px(x + 1, y, T(base, hi - 2))


def chip(cv, rng, x, y, r=1.5, elong=1.6, under=None):
    """A chipped notch: the bare inside one tone darker, a lit lower-right lip."""
    w = int(r * 2 * elong) + 3
    h = int(r * 2) + 3
    m = ell(w, h, w / 2, h / 2, r * elong, r)
    for j in range(h):
        for i in range(w):
            if not m[j, i]:
                continue
            X, Y = x + i - w // 2, y + j - h // 2
            if under:
                cv.px(X, Y, under)
            else:
                sh(cv, X, Y, -2 if (j < h / 2 or i < w / 2) else -1)
    for j in range(h):
        for i in range(w):
            if m[j, i]:
                continue
            if (j > 0 and m[j - 1, i]) or (i > 0 and m[j, i - 1]):
                sh(cv, x + i - w // 2, y + j - h // 2, 1)


def scratch(cv, x0, y0, x1, y1, n=1):
    """A scratch: the pixels along a line stepped n tones (light scuff or dark gouge)."""
    pts = []
    dx, dy = x1 - x0, y1 - y0
    L = max(1, int(max(abs(dx), abs(dy))))
    for k in range(L + 1):
        pts.append((x0 + dx * k / L, y0 + dy * k / L))
    for (x, y) in pts:
        sh(cv, x, y, n)


def rune_word(cv, x, y, s, c, rng=None, wobble=False):
    return pixel.text(cv, x, y, s, c, rng, wobble)


def micro_runes(cv, rng, x, y, w, c, rows=1, gap=3):
    """Tiny hand-written rune marks (2-3 px glyphs) for labels too small for the
    3x5 script: a stroke, a hook, a dot - grouped into words."""
    for r in range(rows):
        xx = x
        yy = y + r * gap
        while xx < x + w - 1:
            k = rng.randint(0, 5)
            if k == 0:
                cv.px(xx, yy, c); cv.px(xx, yy + 1, c)
                xx += 2
            elif k == 1:
                cv.px(xx, yy, c); cv.px(xx + 1, yy, c); cv.px(xx + 1, yy + 1, c)
                xx += 3
            elif k == 2:
                cv.px(xx, yy + 1, c); cv.px(xx + 1, yy, c)
                xx += 3
            elif k == 3:
                cv.px(xx, yy, c); cv.px(xx, yy + 1, c); cv.px(xx + 1, yy + 1, c)
                xx += 3
            elif k == 4:
                cv.px(xx, yy, c)
                xx += 2
            else:
                xx += 1                       # word gap
            if xx >= x + w - 1:
                break


# ---------------------------------------------------------------- finish
def clean(cv, passes=1):
    """Despeckle in place (call after the base shading, before the fine details)."""
    cv.a = AP.despeckle(cv.a, passes)
    return cv


def tidy(a):
    """Despeckle, but only the low-contrast strays: a lone pixel one tone off the
    colour most of its neighbours share (same ramp) joins them; strong accents -
    glints, rivets, cast bumps, pits - are left where they were put."""
    a = np.asarray(a).copy()
    d = AP.despeckle(a)
    ch = np.nonzero(np.any(d != a, axis=2))
    for y, x in zip(*ch):
        o = LOOKUP.get(tuple(int(v) for v in a[y, x, :3]))
        nw = LOOKUP.get(tuple(int(v) for v in d[y, x, :3]))
        if o and nw and o[0] == nw[0] and abs(o[1] - nw[1]) <= 1:
            a[y, x] = d[y, x]
    return a


def finish(cv, despeckle='tidy', keep=None):
    """Despeckle stray pixels, then the selective outline (art must keep a
    1 px transparent margin). keep: (h, w) bool mask of pixels the despeckle
    must not touch (glints, rivets)."""
    a = cv.a.copy()
    if despeckle == 'tidy':
        a = tidy(a)
    elif despeckle:
        d = AP.despeckle(a)
        if keep is not None:
            d[keep] = a[keep]
        a = d
    out = Canvas(cv.w, cv.h)
    out.a = AP.selout(a)
    return out


def margin(cv, p=1):
    out = Canvas(cv.w + 2 * p, cv.h + 2 * p)
    out.blit(cv, p, p)
    return out


# ---------------------------------------------------------------- shadows + placement
def _blend_shadow(sh_a, x, y, alpha):
    if 0 <= y < sh_a.shape[0] and 0 <= x < sh_a.shape[1]:
        sh_a[y, x] = max(sh_a[y, x], alpha)


def contact_shadow(W, H, art, ax, ay, strength=1.0, spread=1.0, lean=1.0, foot_rows=3):
    """Alpha (H x W) of the shadow an object casts onto the surface it stands on:
    a dark contact line right under its foot, a soft pool under it, and a
    longer cast leaning to the right (the light is upper left)."""
    al = art.a[..., 3] > 0
    rows = np.nonzero(al.any(axis=1))[0]
    sa = np.zeros((H, W), np.int32)
    if len(rows) == 0:
        return sa
    rb = rows[-1]
    foot = al[max(0, rb - foot_rows + 1):rb + 1].any(axis=0)
    xs = np.nonzero(foot)[0]
    x0, x1 = xs[0] + ax, xs[-1] + ax
    cy = rb + ay + 0.5
    cx = (x0 + x1) / 2 + 0.5
    rx = (x1 - x0) / 2 + 2.0 * spread
    ry = max(1.5, min(4.5, rx * 0.16))
    yy, xx = np.mgrid[0:H, 0:W]
    # the pool, offset a little to the right
    d = ((xx + 0.5 - cx - 1.0 * lean) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2
    sa = np.where(d <= 1.0, 52, sa)
    sa = np.where(d <= 0.72, 84, sa)
    sa = np.where(d <= 0.38, 112, sa)
    # the longer cast to the right
    d2 = ((xx + 0.5 - cx - rx * 0.35 * lean) / (rx * 0.95)) ** 2 + ((yy + 0.5 - cy + 0.4) / (ry * 0.8)) ** 2
    sa = np.where((d2 <= 1.0) & (sa < 46), 46, sa)
    # the dark contact line right under the foot
    for x in range(x0, x1 + 1):
        if foot[x - ax]:
            for k, al_ in ((0, 150), (1, 104)):
                yy_ = rb + ay + 1 + k
                if 0 <= yy_ < H and 0 <= x < W:
                    sa[yy_, x] = max(sa[yy_, x], al_)
    sa = (sa * strength).astype(np.int32)
    return sa


def drop_shadow(W, H, art, ax, ay, dx=3, dy=3, core=78, soft=42):
    """Alpha of a soft drop shadow on the wall behind: a core offset by
    (dx-1, dy-1) and a softer rim at (dx, dy)."""
    al = art.a[..., 3] > 0
    sa = np.zeros((H, W), np.int32)
    h, w = al.shape
    for (ox, oy, a) in ((dx, dy, soft), (dx - 1, dy - 1, core)):
        ys, xs = np.nonzero(al)
        ys2, xs2 = ys + ay + oy, xs + ax + ox
        ok = (ys2 >= 0) & (ys2 < H) & (xs2 >= 0) & (xs2 < W)
        cur = sa[ys2[ok], xs2[ok]]
        sa[ys2[ok], xs2[ok]] = np.maximum(cur, a)
    return sa


def compose(art, W, H, ax, ay=0, shadow='none', **kw):
    """Final sprite W x H: shadow alpha under the art placed at (ax, ay)."""
    out = Canvas(W, H)
    if shadow == 'contact':
        sa = contact_shadow(W, H, art, ax, ay, **kw)
    elif shadow == 'drop':
        sa = drop_shadow(W, H, art, ax, ay, **kw)
    elif shadow == 'drop_far':
        sa = drop_shadow(W, H, art, ax, ay, dx=5, dy=6, core=50, soft=30)
    else:
        sa = None
    if sa is not None:
        m = sa > 0
        out.a[m, 0], out.a[m, 1], out.a[m, 2] = SHADOW
        out.a[m, 3] = np.clip(sa[m], 0, 255)
    al = art.a[..., 3] > 0
    ys, xs = np.nonzero(al)
    ys2, xs2 = ys + ay, xs + ax
    ok = (ys2 >= 0) & (ys2 < H) & (xs2 >= 0) & (xs2 < W)
    out.a[ys2[ok], xs2[ok]] = art.a[ys[ok], xs[ok]]
    return out


def soot(cv, m, t, starts, amp=0.06, scale=7.0, seed=0.0, dither_rows=True):
    """Darken the pixels of mask m in clean tone bands: one tone where the field t
    passes each value in `starts`. The band edges wander (smooth noise), with a
    single checker row on each edge - clusters, not dither soup."""
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    nz = (WG.noise2(xx / scale, yy / (scale * 0.6), seed) - 0.5) * 2 * amp
    tt = t + nz
    for st in starts:
        hit = m & (tt > st)
        edge = m & (tt > st - 0.035) & ~hit & (((xx + yy).astype(int) % 2) == 0) if dither_rows else np.zeros_like(m)
        sh_mask(cv, hit | edge, -1)


def burlap(cv, m, ramp_name='paper'):
    """Burlap weave on the shaded pixels of mask m: a darker thread crossing
    every few pixels in the middle tones, a lit thread on the lit tones."""
    h, w = m.shape
    for (y, x) in zip(*np.nonzero(m)):
        hit = LOOKUP.get(cv.get(x, y)[:3])
        if not hit or hit[0] != ramp_name:
            continue
        i = hit[1]
        if (x + 2 * y) % 5 == 0 and i >= 1:
            sh(cv, x, y, -1)
        elif (2 * x - y) % 7 == 0 and i >= 2:
            sh(cv, x, y, -1)
        elif (x + 2 * y) % 5 == 2 and 1 <= i <= 3 and (x // 3 + y) % 2:
            sh(cv, x, y, 1)
