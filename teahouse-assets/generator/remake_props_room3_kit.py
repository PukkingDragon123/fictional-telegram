"""Drawing kit for the remade room-3 props (same size as the pack, more detail).

Every helper works on pixel.Canvas and palette names, and stays inside the
pack's ramps. The shading helpers return light values so each prop can snap
them to its own ramp with hand-picked cut points (clean tone clusters, no
noise); details are then placed by hand on top.

  ell(...)            float ellipse mask (half-pixel centres)
  turned(...)         light values of a turned (lathe) form: cylinder light from the
                      upper left, a core shadow and reflected light on the far edge
  snap(...)           light values -> ramp colours with chosen cut points
  crackle(...)        a hairline crackle network for glazes (sparse, hand-like)
  hand(...)           handwriting in the teahouse runes: slanted, uneven, ligatures
  outline(...)        selective outline (darker shade of the touching colour)
  place(...)          a finished sprite in the pack's box, with its baked shadow
"""
import math
import random
import numpy as np
from pixel import Canvas, PAL, RAMPS, LOOKUP, step, RUNES, FONT
import ash_palette as AP

LIGHT = np.array([-0.58, -0.62, 0.53])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
SHADOW = (24, 12, 22)


def rgb(c):
    return tuple(PAL[c]) if isinstance(c, str) else tuple(int(v) for v in c[:3])


def put(cv, m, c, ox=0, oy=0):
    """Paint mask m (h, w) with colour c at (ox, oy)."""
    h, w = m.shape
    H, W = cv.a.shape[:2]
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    reg = cv.a[y0:y1, x0:x1]
    if c is None:
        reg[sub] = 0
    else:
        reg[sub] = (*rgb(c), 255)


def shift(cv, m, n, only=None):
    """Step every masked pixel n along its own ramp (only: ramp names)."""
    a = cv.a
    sel = m & (a[..., 3] > 0)
    if not sel.any():
        return
    cols = a[..., :3][sel]
    uniq, inv = np.unique(cols.reshape(-1, 3), axis=0, return_inverse=True)
    new = []
    for c in uniq:
        t = tuple(int(v) for v in c)
        hit = LOOKUP.get(t)
        if only is not None and (not hit or hit[0] not in only):
            new.append(t)
        else:
            new.append(step(t, n))
    a[..., :3][sel] = np.array(new, np.uint8)[inv.reshape(-1)]


def grid(h, w):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return yy, xx


def ell(h, w, cx, cy, rx, ry):
    yy, xx = grid(h, w)
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def poly(h, w, pts):
    from PIL import Image, ImageDraw
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=1)
    return np.array(im, bool)


def spline(pts, closed=True, n=6):
    P = list(pts)
    P = ([P[-1]] + P + [P[0], P[1]]) if closed else ([P[0]] + P + [P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(q, float) for q in P[i - 1:i + 3])
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(np.array(P[-2], float))
    return [tuple(p) for p in out]


def blob(h, w, pts):
    """A smooth closed shape through hand-placed points."""
    return poly(h, w, spline(pts, True, 8))


def stroke(h, w, pts, width=1, closed=False):
    from PIL import Image, ImageDraw
    im = Image.new('L', (w, h), 0)
    c = spline(pts, closed, 8) if len(pts) > 2 else [tuple(map(float, p)) for p in pts]
    ImageDraw.Draw(im).line(c + ([c[0]] if closed else []), fill=1, width=width)
    return np.array(im, bool)


def line(cv, x0, y0, x1, y1, c):
    cv.line(x0, y0, x1, y1, c)


def sh(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def edge(m):
    return m & ~(sh(m, 1, 0) & sh(m, -1, 0) & sh(m, 0, 1) & sh(m, 0, -1))


def solid(cv):
    return cv.a[..., 3] > 0


# ---------------------------------------------------------------- light
def turned(h, w, cx, y0, hws, tilt=0.0, refl=0.22, light=LIGHT, centres=None, wrap=0.4):
    """Light values of a turned form. hws[i] = half width of row y0 + i (float);
    centres[i] optional per-row centre. Returns (mask, v, u) arrays (h, w):
    v in about 0..1.15, u = -1 (left edge) .. 1 (right edge). wrap: half-Lambert
    wrap so the light rolls round the form (broad lit side, a narrow core shadow)."""
    m = np.zeros((h, w), bool)
    v = np.zeros((h, w))
    U = np.zeros((h, w))
    n = len(hws)
    for i, hw in enumerate(hws):
        y = y0 + i
        if not (0 <= y < h) or hw <= 0.2:
            continue
        c = centres[i] if centres is not None else cx
        slope = (hws[min(n - 1, i + 1)] - hws[max(0, i - 1)]) / 2.0
        xs = np.arange(int(math.floor(c - hw)), int(math.ceil(c + hw)) + 1)
        u = (xs + 0.5 - c) / hw
        ok = (np.abs(u) <= 1.0) & (xs >= 0) & (xs < w)
        xs, u = xs[ok], u[ok]
        nz = np.sqrt(np.clip(1 - u * u, 0, 1))
        N = np.stack([u, -slope * nz + tilt, nz], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
        d = np.clip((N @ light + wrap) / (1 + wrap), 0, 1)
        val = 0.1 + 0.95 * d
        val += refl * np.clip((u - 0.62) / 0.38, 0, 1) ** 1.5           # bounce light on the far rim
        m[y, xs] = True
        v[y, xs] = val
        U[y, xs] = u
    return m, v, U


def vessel(h, w, cx, ytop, ybot, hw_of, ry, tilt=0.0, refl=0.22, light=LIGHT, wrap=0.4):
    """A turned vessel seen from a little above: body from the rim ellipse (centre
    ytop) down to the base ellipse (centre ybot), both with vertical radius ry
    (scaled with the width). hw_of(t) = half width, t 0 (rim) .. 1 (base).
    Returns (mask, v, u) of the outside wall (the rim's far half is not in it)."""
    n = int(math.ceil(ybot + ry)) - int(math.floor(ytop)) + 2
    y0 = int(math.floor(ytop))
    hws = []
    for i in range(n):
        y = y0 + i + 0.5
        t = np.clip((y - ytop) / max(0.5, ybot - ytop), 0, 1)
        hws.append(hw_of(t))
    m, v, U = turned(h, w, cx, y0, hws, tilt, refl, light, wrap=wrap)
    yy, xx = grid(h, w)
    hw_top, hw_bot = hw_of(0.0), hw_of(1.0)
    ut = np.clip((xx + 0.5 - cx) / hw_top, -1, 1)
    ub = np.clip((xx + 0.5 - cx) / hw_bot, -1, 1)
    top = ytop - ry * np.sqrt(1 - ut ** 2)              # the far edge of the rim
    bot = ybot + ry * (hw_bot / hw_top) * np.sqrt(1 - ub ** 2)
    m &= (yy + 0.5 >= top) & (yy + 0.5 <= bot + 0.5)
    return m, v, U


def dome(h, w, m, R=None, light=LIGHT, amb=0.12):
    """Light values of a rounded mass from its silhouette (distance field height)."""
    from shade import distance, _blur
    d = _blur(distance(m), 2) * m
    R = R or max(2.0, d.max())
    t = np.clip(d / R, 0, 1)
    hf = np.sqrt(1 - (1 - t) ** 2) * R
    gy, gx = np.gradient(hf)
    N = np.dstack([-gx, -gy, np.ones_like(hf)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    return np.where(m, amb + 0.95 * np.clip(N @ light, 0, 1), 0)


def snap(cv, m, v, ramp, cuts, ox=0, oy=0):
    """Snap light values to ramp colours: ramp[i] where v passes cuts[i-1]."""
    idx = np.zeros(v.shape, int)
    for c in cuts:
        idx += (v > c)
    idx = np.clip(idx, 0, len(ramp) - 1)
    for i, c in enumerate(ramp):
        put(cv, m & (idx == i), c, ox, oy)
    return idx


def despeckle(cv, passes=1):
    cv.a = AP.despeckle(cv.a, passes)
    return cv


def outline(cv, dark=9, lit=2):
    """Selective outline in the 1 px margin: the darkest shade of the touching
    colour's ramp on the shadow side (a bold, clear silhouette), only `lit` steps
    darker on the lit top-left."""
    cv.a = AP.selout(cv.a, steps=dark, lit_steps=lit)
    return cv


def darken_outline(cv, extra=1, sides='br'):
    """Push the outer edge pixels on the shadow side one more step (bolder silhouette)."""
    s = solid(cv)
    m = np.zeros_like(s)
    if 'b' in sides:
        m |= s & ~sh(s, 0, -1)
    if 'r' in sides:
        m |= s & ~sh(s, -1, 0)
    shift(cv, m, -extra)


# ---------------------------------------------------------------- texture by hand
def crackle(m, rng, n=6, length=(4, 9), turn=0.9, branch=0.35):
    """Hairline crackle: short wandering lines that fork, kept inside m."""
    h, w = m.shape
    out = np.zeros_like(m)
    ys, xs = np.nonzero(m)
    if not len(ys):
        return out
    for _ in range(n):
        i = rng.randrange(len(ys))
        x, y = float(xs[i]), float(ys[i])
        a = rng.uniform(0, 2 * math.pi)
        todo = [(x, y, a, rng.randint(*length))]
        while todo:
            x, y, a, L = todo.pop()
            for _k in range(L):
                xi, yi = int(round(x)), int(round(y))
                if not (0 <= xi < w and 0 <= yi < h) or not m[yi, xi]:
                    break
                out[yi, xi] = True
                if rng.random() < 0.35:
                    a += rng.uniform(-turn, turn)
                dx, dy = math.cos(a), math.sin(a)
                if abs(dx) > abs(dy):           # step one pixel along the main axis
                    x += math.copysign(1, dx); y += dy / abs(dx)
                else:
                    y += math.copysign(1, dy); x += dx / abs(dy)
                if rng.random() < branch / L:
                    todo.append((x, y, a + rng.choice((-1, 1)) * rng.uniform(0.9, 1.6), max(2, L // 2)))
    return out


def hand(cv, x, y, s, c, rng, slant=1, light=None, gap=1, connect=0.35, bob=0.25):
    """Handwriting in the runes: each glyph leans (top rows pushed right), sits on a
    wandering baseline, some neighbours are joined by a pen drag, and the ink runs
    lighter (light) toward the end of a stroke. Returns the end x."""
    cx = x
    base = 0
    prev_end = None
    for ch in s.upper():
        if ch == ' ':
            cx += 3
            prev_end = None
            continue
        g = RUNES.get(ch) or FONT.get(ch) or FONT[' ']
        if rng.random() < bob:
            base = max(-1, min(1, base + rng.choice((-1, 1))))
        pts = []
        for gy, row in enumerate(g):
            off = slant if gy < 2 else 0
            for gx, v in enumerate(row):
                if v == '#':
                    pts.append((cx + gx + off, y + gy + base))
        for (px_, py_) in pts:
            cv.px(px_, py_, c)
        if light and pts:
            # the pen lifts: the last pixel of the lowest row fades
            lx, ly = max(pts, key=lambda p: (p[1], p[0]))
            cv.px(lx, ly, light)
        if prev_end and pts and rng.random() < connect:
            lx, ly = prev_end
            fx, fy = min(pts, key=lambda p: (p[0], -p[1]))
            if fx - lx == 2:
                cv.px(lx + 1, max(ly, fy), c)
        if pts:
            prev_end = max(pts, key=lambda p: (p[0], p[1]))
        cx += 3 + gap
    return cx


def latin(cv, x, y, s, c):
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(g):
            for gx, v in enumerate(row):
                if v == '#':
                    cv.px(cx + gx, y + gy, c)
        cx += 4
    return cx


# ---------------------------------------------------------------- finishing
def contact_shadow(out, art_mask, strength=1.0, spread=2.5):
    """A soft contact shadow under the footprint of art_mask (in out's coords)."""
    rows = np.nonzero(art_mask.any(axis=1))[0]
    if not len(rows):
        return
    rb = rows[-1]
    foot = art_mask[max(0, rb - 2):rb + 1].any(axis=0)
    xs = np.nonzero(foot)[0]
    x0, x1 = xs[0], xs[-1]
    cx = (x0 + x1) / 2 + 0.5
    rx = (x1 - x0) / 2 + spread
    ry = max(1.6, min(5.0, rx * 0.17))
    yy, xx = grid(*out.a.shape[:2])
    d = ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - (rb + 0.5)) / ry) ** 2
    al = np.where(d < 0.45, 125, np.where(d < 0.8, 85, 50)) * strength
    m = (d <= 1) & (out.a[..., 3] == 0)
    out.a[m] = np.concatenate([np.broadcast_to(np.array(SHADOW, np.uint8), (m.sum(), 3)),
                               al[m].astype(np.uint8)[:, None]], axis=1)


def drop_shadow(out, art_mask, dx=3, dy=3, alpha=62):
    m = sh(art_mask, dx, dy) & (out.a[..., 3] == 0)
    out.a[m] = (*SHADOW, alpha)


def place(core, box_w, box_h, ox, oy, shadow='none', **kw):
    """The finished core sprite in the pack's box (w, h) at offset (ox, oy),
    with its shadow baked in (semi-transparent)."""
    out = Canvas(box_w, box_h)
    out.blit(core, ox, oy)
    art = out.a[..., 3] == 255
    if shadow == 'contact':
        contact_shadow(out, art, **kw)
    elif shadow == 'drop':
        drop_shadow(out, art, **kw)
    elif callable(shadow):
        shadow(out, art)
    return out


def curve(h, w, x0, x1, fy):
    """A continuous 1 px line y = fy(x) for x in [x0, x1] (no gaps on steep parts)."""
    m = np.zeros((h, w), bool)
    prev = None
    for x in range(int(x0), int(x1) + 1):
        y = int(round(fy(x + 0.5)))
        if 0 <= x < w:
            if prev is not None and abs(y - prev) > 1:
                for yy_ in range(min(y, prev) + 1, max(y, prev)):
                    if 0 <= yy_ < h:
                        m[yy_, x] = True
            if 0 <= y < h:
                m[y, x] = True
        prev = y
    return m


def bow_line(h, w, cx, hw, y, depth, u0=-0.95, u1=0.95):
    """A ring round a turned form seen from above: bows down by `depth` at the front."""
    return curve(h, w, cx + u0 * hw, cx + u1 * hw,
                 lambda x: y + depth * math.sqrt(max(0.0, 1 - ((x - cx) / hw) ** 2)))


# tiny handwriting for small pages: each letter a 2-3 px wide, 2-3 px tall mark
_SCRAWL = [['##', '.#'], ['#.', '##'], ['.#', '##'], ['#', '#'], ['##', '#.'], ['.#.', '###'], ['#.#', '.#.'],
           ['##.', '.##'], ['#', '#', '#'], ['.#', '.#', '##'], ['##', '#.', '#.']]


def scrawl(cv, x, y, w, c, rng, light=None, words=(2, 5)):
    """A line of small handwriting: words of tiny marks on a 2 px x-height, some
    with ascenders, a space between words. y is the baseline row."""
    cx = x
    while cx < x + w - 3:
        n = rng.randint(*words)
        for _ in range(n):
            g = rng.choice(_SCRAWL)
            gw = max(len(r) for r in g)
            if cx + gw > x + w:
                break
            for gy, row in enumerate(g):
                for gx, v in enumerate(row):
                    if v == '#':
                        cv.px(cx + gx, y - (len(g) - 1) + gy, c)
            cx += gw
        if light:
            cv.px(cx, y, light)
        cx += 2
    return cx


def bumps(h, w, items, light=LIGHT):
    """A lumpy mass made of round bumps [(cx, cy, r), ...]: each pixel is lit by the
    bump it belongs to (nearest centre inside), so the mass reads as clustered
    lumps (moss cushions, cork granules) rather than noise. Returns (mask, v)."""
    yy, xx = grid(h, w)
    best = np.full((h, w), 1e9)
    v = np.zeros((h, w))
    m = np.zeros((h, w), bool)
    for (cx, cy, r) in items:
        dx, dy = (xx + 0.5 - cx) / r, (yy + 0.5 - cy) / r
        d = dx * dx + dy * dy
        inside = d <= 1.0
        nz = np.sqrt(np.clip(1 - d, 0, 1))
        N = np.stack([dx, dy, nz + 0.25], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
        val = 0.1 + 0.95 * np.clip((N @ light + 0.3) / 1.3, 0, 1)
        take = inside & (d < best)
        v[take] = val[take]
        best[take] = d[take]
        m |= inside
    return m, v


MOSS = ['leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4']


def moss(cv, rng, x, y, w, h, base_only=True, cuts=(0.3, 0.5, 0.72, 0.95), stalks=0):
    """A moss cushion sitting on y (its base row), x..x+w: lumpy bumps, each lit from
    the upper left, a darker underside, a few spore stalks with copper capsules."""
    H, W = cv.a.shape[:2]
    items = []
    px_ = x + rng.uniform(0.5, 1.5)
    while px_ < x + w - 1:
        r = rng.uniform(1.4, 2.8) * (0.6 + 0.4 * math.sin(math.pi * (px_ - x) / w))
        items.append((px_, y + 0.5 - r * rng.uniform(0.2, 0.9) * h / 4.0, max(1.2, r)))
        if rng.random() < 0.5:
            items.append((px_ + rng.uniform(-1, 1), y + 0.5 - r * 0.2, max(1.0, r * 0.8)))
        px_ += r * rng.uniform(0.9, 1.4)
    m, v = bumps(H, W, items)
    m &= (np.mgrid[0:H, 0:W][0] <= y)
    if base_only:
        m &= solid(cv) | sh(solid(cv), 0, -1) | sh(solid(cv), 0, -2)
    v = v - 0.18 * (np.mgrid[0:H, 0:W][0] >= y)                        # the underside where it meets the ledge
    under = sh(m, 0, 1) & ~m & solid(cv)
    shift(cv, under, -1)
    snap(cv, m, v, MOSS, list(cuts))
    for _ in range(stalks):
        ys, xs = np.nonzero(m)
        if not len(ys):
            break
        i = rng.randrange(len(ys))
        sx = xs[i]
        top = int(np.nonzero(m[:, sx])[0].min())
        ln = rng.randint(2, 3)
        for k in range(1, ln + 1):
            cv.px(sx, top - k, 'gold2')
        cv.px(sx, top - ln - 1, 'copper3')
    return m
