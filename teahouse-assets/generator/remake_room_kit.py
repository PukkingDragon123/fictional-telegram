"""Shared tools for the remade rooms (remake_room_*.py). Same density as the pack:
640x360 per room, 2560x360 for the four, every coordinate as in layout.py / scene.json.

  palette    C(name), put(), shift(): colours only ever come from pixel.RAMPS and lighting is
             done by stepping a colour along its own ramp (vectorised here)
  raycast()  one-point perspective for a room: the box of the room plus axis-aligned timber
             boxes (rafters, tie beams, posts...). Each pixel gets the surface it sees, the
             way that surface faces (so it can be lit from the upper left) and its 3D
             coordinates, so grain, seams and wear can be laid on in perspective.
  masks      soft noise, blobs, grow/shrink, edges
  finish     despeckle restricted to a region, selective outline
"""
import math
import numpy as np
from pixel import PAL, RAMPS, LOOKUP, Canvas
import ash_palette as AP
from layout import SW, SH, EYE_Y, BX, CEIL_Y, FLOOR, F_DEPTH

HALF = SW / 2 - BX
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

# surfaces of the room box
BACK, CEIL, LWALL, RWALL, FLOORL = 0, 1, 2, 3, 4
# which way a face looks (its normal): left, right, up (a top), down (an underside), front (at you)
FL, FR, FU, FD, FF = 0, 1, 2, 3, 4


# ---------------------------------------------------------------- palette
def C(name):
    return np.array(PAL[name], np.uint8)


def put(img, mask, name):
    """Paint a palette colour into an RGB(A) array where mask is set."""
    c = PAL[name] if isinstance(name, str) else tuple(name)
    if img.shape[-1] == 4:
        img[mask] = (*c, 255)
    else:
        img[mask] = c


_ALL = {}
for _r, _cols in RAMPS.items():
    for _i, _c in enumerate(_cols):
        _ALL.setdefault(_c, (_r, _i))


def shift(img, mask, n, keep_dark=False, ramps=None):
    """Step every masked palette colour n steps along its own ramp (n: int or int array the
    shape of mask). Colours not in a ramp are left alone."""
    if not np.any(mask):
        return
    rgb = img[..., :3]
    cols = rgb[mask]
    nn = np.broadcast_to(np.asarray(n), mask.shape)[mask] if np.ndim(n) else np.full(len(cols), int(n))
    key = (cols[:, 0].astype(np.int64) << 16) | (cols[:, 1].astype(np.int64) << 8) | cols[:, 2]
    uk, inv = np.unique(key, return_inverse=True)
    inv = inv.reshape(-1)
    out = cols.copy()
    for ui, kk in enumerate(uk):
        c = (int(kk >> 16) & 255, int(kk >> 8) & 255, int(kk) & 255)
        hit = LOOKUP.get(c) or _ALL.get(c)
        if not hit or (ramps and hit[0] not in ramps):
            continue
        r, i = hit
        if keep_dark and i == 0:
            continue
        sel = inv == ui
        cs = np.array(RAMPS[r], np.uint8)
        lo = 1 if keep_dark else 0
        out[sel] = cs[np.clip(i + nn[sel], lo, len(cs) - 1)]
    rgb[mask] = out


def ramp_idx(img):
    """(ramp name array, index array) for an RGB image (None / -1 off-palette)."""
    key = (img[..., 0].astype(np.int64) << 16) | (img[..., 1].astype(np.int64) << 8) | img[..., 2]
    uk, inv = np.unique(key, return_inverse=True)
    idx = np.full(len(uk), -1)
    for i, kk in enumerate(uk):
        c = (int(kk >> 16) & 255, int(kk >> 8) & 255, int(kk) & 255)
        hit = LOOKUP.get(c) or _ALL.get(c)
        if hit:
            idx[i] = hit[1]
    return idx[inv].reshape(key.shape)


def tone(ramp, i):
    cs = RAMPS[ramp]
    return cs[int(max(0, min(len(cs) - 1, i)))]


def paint_ramp(img, mask, ramp, idx):
    """Write RAMPS[ramp][idx] (idx int array) where mask."""
    cs = np.array(RAMPS[ramp], np.uint8)
    ii = np.clip(np.broadcast_to(np.asarray(idx), mask.shape)[mask], 0, len(cs) - 1).astype(int)
    img[..., :3][mask] = cs[ii]
    if img.shape[-1] == 4:
        img[..., 3][mask] = 255


RAMP_NAMES = list(RAMPS.keys())
RID = {n: i for i, n in enumerate(RAMP_NAMES)}


class Paint:
    """A canvas of (ramp, tone index) per pixel. Light and shade are added to the index, so a
    surface stays in its own ramp however it is lit; render() turns it into RGBA."""

    def __init__(self, h, w):
        self.h, self.w = h, w
        self.r = np.full((h, w), -1, np.int16)
        self.i = np.zeros((h, w), np.int16)

    def fill(self, m, ramp, idx):
        self.r[m] = RID[ramp]
        self.i[m] = np.broadcast_to(np.asarray(idx), m.shape)[m] if np.ndim(idx) else idx

    def add(self, m, n):
        if np.ndim(n):
            self.i[m] += np.broadcast_to(np.asarray(n), m.shape)[m].astype(np.int16)
        else:
            self.i[m] += int(n)

    def is_(self, ramp):
        return self.r == RID[ramp]

    def clear(self, m):
        self.r[m] = -1

    def render(self):
        out = np.zeros((self.h, self.w, 4), np.uint8)
        for rid in np.unique(self.r):
            if rid < 0:
                continue
            m = self.r == rid
            cs = np.array(RAMPS[RAMP_NAMES[rid]], np.uint8)
            out[m, :3] = cs[np.clip(self.i[m], 0, len(cs) - 1)]
            out[m, 3] = 255
        return out


# ---------------------------------------------------------------- noise
def hashf(*a):
    """Deterministic 0..1 hash of numbers/arrays."""
    h = 0.0
    for i, v in enumerate(a):
        h = h + np.asarray(v, float) * (127.1 + 211.7 * i)
    h = np.sin(h + 0.371) * 43758.5453
    return h - np.floor(h)


def vnoise(x, y, seed=0.0):
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = hashf(ix, iy, seed)
    b = hashf(ix + 1, iy, seed)
    c = hashf(ix, iy + 1, seed)
    d = hashf(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a + (a - b - c + d) * ux) * uy


def fbm(x, y, seed=0.0, oct=3):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        v = v + amp * vnoise(x * (2 ** o), y * (2 ** o), seed + o * 17.3)
        tot += amp
        amp *= 0.5
    return v / tot


def grid(h=SH, w=SW, x0=0, y0=0):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return yy + y0, xx + x0


def bayer(h, w, x0=0, y0=0):
    yy, xx = np.mgrid[0:h, 0:w]
    return BAYER4[(yy + y0) % 4, (xx + x0) % 4]


# ---------------------------------------------------------------- masks
def sh(m, dy, dx):
    """Shift a mask by (dy, dx) with zero fill: out[y, x] = m[y - dy, x - dx]."""
    out = np.zeros_like(m)
    h, w = m.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
        m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def grow(m, n=1, diag=False):
    for _ in range(n):
        o = m | sh(m, 1, 0) | sh(m, -1, 0) | sh(m, 0, 1) | sh(m, 0, -1)
        if diag:
            o |= sh(m, 1, 1) | sh(m, -1, -1) | sh(m, 1, -1) | sh(m, -1, 1)
        m = o
    return m


def shrink(m, n=1):
    for _ in range(n):
        m = m & sh(m, 1, 0) & sh(m, -1, 0) & sh(m, 0, 1) & sh(m, 0, -1)
    return m


def blob(rng, w, h, n=6, rmin=0.25, rmax=0.5, squash=1.0):
    """A lumpy blob filling roughly w x h (union of ellipses)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float) + 0.5
    m = np.zeros((h, w), bool)
    m |= ((xx - w / 2) / (w * 0.36)) ** 2 + ((yy - h / 2) / (h * 0.36)) ** 2 <= 1
    for _ in range(n):
        cx, cy = rng.uniform(w * 0.2, w * 0.8), rng.uniform(h * 0.2, h * 0.8)
        r = rng.uniform(rmin, rmax) * min(w, h)
        m |= ((xx - cx) / (r * squash)) ** 2 + ((yy - cy) / r) ** 2 <= 1
    return m


def stamp(dst, m, x, y):
    """Place a local mask into a full-size mask at (x, y), clipped."""
    H, W = dst.shape
    h, w = m.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        dst[y0:y1, x0:x1] |= m[y0 - y:y1 - y, x0 - x:x1 - x]
    return dst


def line_pts(x0, y0, x1, y1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    return [(int(round(x0 + (x1 - x0) * t / max(1, n - 1))), int(round(y0 + (y1 - y0) * t / max(1, n - 1))))
            for t in range(n)]


# ---------------------------------------------------------------- the room ray caster
def raycast(boxes=(), sag=None, ceil_y=CEIL_Y):
    """Cast a ray through every pixel of one room (room-local, SW x SH).

    boxes: list of dicts with 'id' (int >= 10) and 'box' = (x0, x1, y0, y1, z0, z1) in back-wall
    pixels (x, y) and depth units z (= D: 0 at the back wall, growing towards you, F_DEPTH at the
    eye). sag: {box id: fn(x) -> extra y} bends a box that spans x (a beam that has sagged).
    Returns a dict of (SH, SW) arrays: lab (surface / box id), face (FL..FF), s (1/k), k, xb, yb, D."""
    X = np.broadcast_to(np.arange(SW)[None, :] + 0.5 - SW / 2, (SH, SW)).astype(float)
    Y = np.broadcast_to(np.arange(SH)[:, None] + 0.5 - EYE_Y, (SH, SW)).astype(float)
    inf = 1e9
    with np.errstate(divide='ignore', invalid='ignore'):
        sc = np.where(Y < 0, (ceil_y - EYE_Y) / np.where(Y == 0, -1, Y), inf)
        sl = np.where(X < 0, (BX - SW / 2) / np.where(X == 0, -1, X), inf)
        sr = np.where(X > 0, (SW - BX - SW / 2) / np.where(X == 0, 1, X), inf)
        sf = np.where(Y > 0, (FLOOR - EYE_Y) / np.where(Y == 0, 1, Y), inf)
    s = np.ones((SH, SW))
    lab = np.full((SH, SW), BACK, int)
    face = np.full((SH, SW), FF, int)
    for cand, l, fc in ((sc, CEIL, FD), (sl, LWALL, FR), (sr, RWALL, FL), (sf, FLOORL, FU)):
        m = cand < s
        s[m], lab[m], face[m] = cand[m], l, fc
    sag = sag or {}
    for b in boxes:
        x0, x1, y0, y1, z0, z1 = b['box']
        sa, sb = 1 - z1 / F_DEPTH, 1 - z0 / F_DEPTH            # the z slab, in s
        with np.errstate(divide='ignore', invalid='ignore'):
            ax, bx = (x0 - SW / 2) / X, (x1 - SW / 2) / X
            tx0, tx1 = np.minimum(ax, bx), np.maximum(ax, bx)
            dy = np.zeros_like(X)
            if b['id'] in sag:                                   # bend: y bounds follow x at the front
                dy = sag[b['id']](SW / 2 + X * sa)
            ay, by = (y0 + dy - EYE_Y) / Y, (y1 + dy - EYE_Y) / Y
            ty0, ty1 = np.minimum(ay, by), np.maximum(ay, by)
        tz0, tz1 = sa, sb
        enter = np.maximum(np.maximum(tx0, ty0), tz0)
        exit_ = np.minimum(np.minimum(tx1, ty1), tz1)
        hit = (enter <= exit_) & (enter > 0) & (enter < s)
        if not hit.any():
            continue
        fx = (tx0 >= ty0) & (tx0 >= tz0)
        fy = ~fx & (ty0 >= tz0)
        fc = np.where(fx, np.where(X > 0, FL, FR), np.where(fy, np.where(Y > 0, FU, FD), FF))
        s[hit], lab[hit], face[hit] = enter[hit], b['id'], fc[hit]
    k = 1 / s
    return dict(lab=lab, face=face, s=s, k=k, xb=SW / 2 + X * s, yb=EYE_Y + Y * s, D=F_DEPTH * (1 - s),
                X=X, Y=Y)


def screen_of(x, y, D):
    """Room-local screen position of a 3D point."""
    k = 1 / (1 - D / F_DEPTH)
    return SW / 2 + (x - SW / 2) * k, EYE_Y + (y - EYE_Y) * k


def edges(lab):
    """Per-pixel: does the neighbour (left, right, up, down) belong to a different surface?"""
    l = np.zeros(lab.shape, bool); l[:, 1:] = lab[:, 1:] != lab[:, :-1]
    r = np.zeros(lab.shape, bool); r[:, :-1] = lab[:, :-1] != lab[:, 1:]
    u = np.zeros(lab.shape, bool); u[1:] = lab[1:] != lab[:-1]
    d = np.zeros(lab.shape, bool); d[:-1] = lab[:-1] != lab[1:]
    return l, r, u, d


# ---------------------------------------------------------------- finishing
def despeckle_in(a, region, passes=1):
    """ash_palette.despeckle, applied only inside region."""
    out = AP.despeckle(a, passes)
    res = a.copy()
    res[region] = out[region]
    return res


def selout(a, **kw):
    return AP.selout(a, **kw)


def to_canvas(a):
    cv = Canvas(a.shape[1], a.shape[0])
    cv.a = np.ascontiguousarray(a)
    return cv
