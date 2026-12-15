"""Hand-painted texture painter (numpy only, no bpy): brush strokes, dabs and polygons on a
tileable canvas, then quantised to a small palette so the result reads as painted pixels.

All colours are sRGB hex (0xRRGGBB) or float triples in 0..1 (sRGB). Canvases wrap in both
axes when `wrap=True` (tileable textures); cards (wrap=False) clip at the edges.

    c = Canvas(128, 128, seed=3)
    c.fill(0xa86f40)
    c.stroke(10, 20, angle=0, length=40, width=2, color=0xbb824e, alpha=0.6)
    c.quantize(18)
    c.save('logs.png')
"""
import math
import zlib
import struct
import numpy as np


def rgb(c):
    if isinstance(c, (tuple, list, np.ndarray)):
        return np.array(c[:3], dtype=np.float64)
    return np.array([((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0])


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def shade(c, k):
    return np.clip(rgb(c) * k, 0, 1)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Canvas:
    def __init__(self, w, h, seed=1, wrap=True, alpha=False):
        self.w, self.h, self.wrap = w, h, wrap
        self.a = np.zeros((h, w, 3), dtype=np.float64)
        self.alpha = np.ones((h, w), dtype=np.float64) if not alpha else np.zeros((h, w), dtype=np.float64)
        self.has_alpha = alpha
        self.rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:h, 0:w]
        self.X, self.Y = xx.astype(np.float64), yy.astype(np.float64)

    # ------------------------------------------------------------ random helpers
    def r(self, a=0.0, b=1.0):
        return float(self.rng.uniform(a, b))

    def ri(self, a, b):
        return int(self.rng.integers(a, b + 1))

    def pick(self, arr):
        return arr[int(self.rng.integers(0, len(arr)))]

    def jitter(self, c, amt=0.06):
        """a colour nudged in value (and a touch in hue) like a brush that picked up a bit more or less paint"""
        k = 1 + self.r(-amt, amt)
        base = rgb(c) * k
        base += self.rng.uniform(-amt * 0.25, amt * 0.25, 3)
        return np.clip(base, 0, 1)

    # ------------------------------------------------------------ low-level blend
    def _region(self, x0, y0, x1, y1):
        """integer pixel ranges (may exceed the canvas when wrapping)"""
        x0, y0, x1, y1 = int(math.floor(x0)), int(math.floor(y0)), int(math.ceil(x1)), int(math.ceil(y1))
        if not self.wrap:
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w - 1, x1), min(self.h - 1, y1)
        return x0, y0, x1, y1

    def _apply(self, x0, y0, mask, color, alpha=1.0, a_out=None):
        """blend `color` (rgb or HxWx3 array) through `mask` (0..1) at pixel offset (x0, y0)"""
        h, w = mask.shape
        if h == 0 or w == 0:
            return
        xs = (np.arange(w) + x0)
        ys = (np.arange(h) + y0)
        if self.wrap:
            xs %= self.w
            ys %= self.h
        else:
            okx = (xs >= 0) & (xs < self.w)
            oky = (ys >= 0) & (ys < self.h)
            mask = mask[oky][:, okx]
            if isinstance(color, np.ndarray) and color.ndim == 3:
                color = color[oky][:, okx]
            xs, ys = xs[okx], ys[oky]
            if len(xs) == 0 or len(ys) == 0:
                return
        m = (mask * alpha)[..., None]
        sub = self.a[np.ix_(ys, xs)]
        col = color if (isinstance(color, np.ndarray) and color.ndim == 3) else rgb(color)[None, None, :]
        self.a[np.ix_(ys, xs)] = sub * (1 - m) + col * m
        if self.has_alpha:
            al = self.alpha[np.ix_(ys, xs)]
            tgt = 1.0 if a_out is None else a_out
            self.alpha[np.ix_(ys, xs)] = al * (1 - m[..., 0]) + tgt * m[..., 0]

    # ------------------------------------------------------------ primitives
    def fill(self, color):
        self.a[:] = rgb(color)
        if self.has_alpha:
            self.alpha[:] = 1.0

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        X0, Y0, X1, Y1 = self._region(x0, y0, x1 - 1, y1 - 1)
        mask = np.ones((Y1 - Y0 + 1, X1 - X0 + 1))
        self._apply(X0, Y0, mask, color, alpha)

    def stroke(self, x, y, angle, length, width, color, alpha=1.0, taper=0.6, wobble=0.0, hard=True):
        """a brush stroke: a capsule from (x, y) along `angle` (radians), width tapering to the ends,
        an optional sideways wobble; hard edges (pixel paint) unless hard=False"""
        dx, dy = math.cos(angle), math.sin(angle)
        x1, y1 = x + dx * length, y + dy * length
        pad = width + abs(wobble) + 2
        X0, Y0, X1, Y1 = self._region(min(x, x1) - pad, min(y, y1) - pad, max(x, x1) + pad, max(y, y1) + pad)
        gx, gy = np.meshgrid(np.arange(X0, X1 + 1) + 0.5, np.arange(Y0, Y1 + 1) + 0.5)
        px, py = gx - x, gy - y
        t = np.clip((px * dx + py * dy) / max(1e-6, length), 0, 1)
        off = wobble * np.sin(t * math.pi * 2 + x * 0.37)
        cx, cy = x + dx * length * t - dy * off, y + dy * length * t + dx * off
        d = np.hypot(gx - cx, gy - cy)
        prof = 1 - taper * (np.abs(t - 0.5) * 2) ** 2
        rad = np.maximum(0.35, width * 0.5 * prof)
        if hard:
            mask = (d <= rad).astype(np.float64)
        else:
            mask = smooth01((rad + 0.5 - d))
        self._apply(X0, Y0, mask, color, alpha)

    def dab(self, x, y, r, color, alpha=1.0, squash=1.0, angle=0.0):
        X0, Y0, X1, Y1 = self._region(x - r - 1, y - r - 1, x + r + 1, y + r + 1)
        gx, gy = np.meshgrid(np.arange(X0, X1 + 1) + 0.5, np.arange(Y0, Y1 + 1) + 0.5)
        ca, sa = math.cos(angle), math.sin(angle)
        u = (gx - x) * ca + (gy - y) * sa
        v = (-(gx - x) * sa + (gy - y) * ca) / max(0.05, squash)
        mask = ((u * u + v * v) <= r * r).astype(np.float64)
        self._apply(X0, Y0, mask, color, alpha)

    def poly(self, pts, color, alpha=1.0, a_out=None):
        """filled polygon (even-odd), pts in pixel coords; wraps"""
        pts = np.asarray(pts, dtype=np.float64)
        X0, Y0, X1, Y1 = self._region(pts[:, 0].min() - 1, pts[:, 1].min() - 1, pts[:, 0].max() + 1, pts[:, 1].max() + 1)
        gx, gy = np.meshgrid(np.arange(X0, X1 + 1) + 0.5, np.arange(Y0, Y1 + 1) + 0.5)
        inside = np.zeros(gx.shape, dtype=bool)
        n = len(pts)
        for i in range(n):
            xa, ya = pts[i]
            xb, yb = pts[(i + 1) % n]
            cond = ((ya > gy) != (yb > gy))
            with np.errstate(divide='ignore', invalid='ignore'):
                xint = (xb - xa) * (gy - ya) / (yb - ya + 1e-12) + xa
            inside ^= cond & (gx < xint)
        self._apply(X0, Y0, inside.astype(np.float64), color, alpha, a_out)

    def line(self, x0, y0, x1, y1, color, width=1.0, alpha=1.0):
        L = math.hypot(x1 - x0, y1 - y0)
        self.stroke(x0, y0, math.atan2(y1 - y0, x1 - x0), L, width, color, alpha, taper=0.0)

    def clear(self, x0, y0, x1, y1):
        """make a rect transparent (cards)"""
        self.a[y0:y1, x0:x1] = 0
        self.alpha[y0:y1, x0:x1] = 0

    # ------------------------------------------------------------ whole-canvas passes
    def value_noise(self, cells, octaves=2, seed_off=0):
        """tileable value noise in 0..1 (cells = grid cells across the width)"""
        out = np.zeros((self.h, self.w))
        amp, tot = 1.0, 0.0
        rng = np.random.default_rng(int(self.rng.integers(0, 1 << 30)) + seed_off)
        for o in range(octaves):
            cx = max(1, int(cells * (2 ** o)))
            cy = max(1, int(round(cx * self.h / self.w)))
            g = rng.uniform(0, 1, (cy, cx))
            fx = self.X / self.w * cx
            fy = self.Y / self.h * cy
            ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
            tx, ty = smooth01(fx - ix), smooth01(fy - iy)
            a = g[iy % cy, ix % cx]
            b = g[iy % cy, (ix + 1) % cx]
            c = g[(iy + 1) % cy, ix % cx]
            d = g[(iy + 1) % cy, (ix + 1) % cx]
            out += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
            tot += amp
            amp *= 0.5
        return out / tot

    def tint_noise(self, cells, amount, octaves=2):
        n = self.value_noise(cells, octaves) - 0.5
        self.a *= (1 + n * 2 * amount)[..., None]
        np.clip(self.a, 0, 1, out=self.a)

    def warm_cool(self, cells, amount):
        """painterly temperature drift: warmer here, cooler there"""
        n = (self.value_noise(cells, 2, 7) - 0.5) * 2 * amount
        self.a[..., 0] *= 1 + n
        self.a[..., 2] *= 1 - n
        np.clip(self.a, 0, 1, out=self.a)

    def quantize(self, n=20, iters=8):
        """k-means palette (n colours) over opaque pixels: crisp painted-pixel colour steps"""
        flat = self.a.reshape(-1, 3)
        op = self.alpha.reshape(-1) > 0.5
        data = flat[op]
        if len(data) == 0:
            return
        # init: spread over luminance
        lum = data @ np.array([0.3, 0.55, 0.15])
        order = np.argsort(lum)
        cent = data[order[np.linspace(0, len(order) - 1, n).astype(int)]].copy()
        for _ in range(iters):
            dist = ((data[:, None, :] - cent[None, :, :]) ** 2).sum(-1)
            lab = dist.argmin(1)
            for k in range(n):
                sel = data[lab == k]
                if len(sel):
                    cent[k] = sel.mean(0)
        dist = ((data[:, None, :] - cent[None, :, :]) ** 2).sum(-1)
        flat[op] = cent[dist.argmin(1)]
        self.a = flat.reshape(self.h, self.w, 3)
        if self.has_alpha:
            self.alpha = (self.alpha > 0.5).astype(np.float64)

    def outline_alpha(self, color, alpha=1.0):
        """an ink rim round opaque shapes (cards): pixels next to transparency get `color`"""
        op = self.alpha > 0.5
        edge = np.zeros_like(op)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(op, dy, 0), dx, 1)
            if not self.wrap:
                if dx == 1: sh[:, 0] = False
                if dx == -1: sh[:, -1] = False
                if dy == 1: sh[0, :] = False
                if dy == -1: sh[-1, :] = False
            edge |= op & ~sh
        c = rgb(color)
        self.a[edge] = self.a[edge] * (1 - alpha) + c * alpha

    def paste(self, other, x0, y0):
        """copy another canvas (with its alpha) into this one at (x0, y0)"""
        h, w = other.h, other.w
        self.a[y0:y0 + h, x0:x0 + w] = other.a
        self.alpha[y0:y0 + h, x0:x0 + w] = other.alpha

    # ------------------------------------------------------------ output
    def save(self, path, alpha=None):
        use_a = self.has_alpha if alpha is None else alpha
        rgb8 = np.clip(np.round(self.a * 255), 0, 255).astype(np.uint8)
        if use_a:
            a8 = np.clip(np.round(self.alpha * 255), 0, 255).astype(np.uint8)
            img = np.concatenate([rgb8, a8[..., None]], axis=2)
        else:
            img = rgb8
        write_png(path, img)


def write_png(path, img):
    """write an 8-bit PNG; palette-indexed when it has <= 256 colours (much smaller), else RGB(A)"""
    h, w, ch = img.shape
    flat = img.reshape(-1, ch)
    uniq, inv = np.unique(flat, axis=0, return_inverse=True)
    inv = inv.reshape(-1)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    out = b'\x89PNG\r\n\x1a\n'
    if len(uniq) <= 256:
        idx = inv.astype(np.uint8).reshape(h, w)
        raw = b''.join(b'\x00' + idx[y].tobytes() for y in range(h))
        out += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0))
        out += chunk(b'PLTE', uniq[:, :3].astype(np.uint8).tobytes())
        if ch == 4:
            out += chunk(b'tRNS', uniq[:, 3].astype(np.uint8).tobytes())
    else:
        ctype = 6 if ch == 4 else 2
        raw = b''.join(b'\x00' + img[y].tobytes() for y in range(h))
        out += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
    out += chunk(b'IDAT', zlib.compress(raw, 9))
    out += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(out)
