"""The title device: a broken teacup, drawn with a pen and washed in watercolour for the title page (a
strip: resting line variants, then the thump of the page landing: the cup rocks on its foot, the shards
hop and settle, tea jumps out of the puddle), and laid in gold leaf on the cover.
Every frame is drawn from its own strokes; nothing is a moved or scaled sprite."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw

W, H = 128, 134
SS = 6
INK = (44, 30, 36)
INK2 = (92, 66, 60)
REST, ACT, FPS = 3, 14, 11
TOP, OUT_H = 30, 102                                   # the rows of the sheet that are printed


def spline(pts, n=14, closed=False):
    P = [np.array(p[:2], float) for p in pts]
    out = []
    k = len(P)
    for i in range(k if closed else k - 1):
        if closed:
            a, b, c, d = P[i - 1], P[i], P[(i + 1) % k], P[(i + 2) % k]
        else:
            a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(k - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


class Sheet:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.a = np.zeros((H, W, 4), np.uint8)
        self.sil = np.zeros((H, W), bool)
        self.lines = np.zeros((H, W), bool)

    def j(self, pts, amt=0.35):
        return [(x + self.rng.uniform(-amt, amt), y + self.rng.uniform(-amt, amt)) for x, y in pts]

    def mask(self, poly):
        im = Image.new('L', (W * SS, H * SS))
        ImageDraw.Draw(im).polygon([(x * SS, y * SS) for x, y in poly], fill=255)
        return np.asarray(im.resize((W, H), Image.BOX)) > 127

    def put(self, m, col):
        self.a[m] = (*col, 255)

    def clear(self, m):
        """a nearer form covers the pen lines behind it"""
        self.lines &= ~m

    def pen(self, pts, w0=0.9, w1=1.9, col=INK, curve=True, tool=True, taper=True, gap=0.0):
        """a pen stroke: lands light, swells, lifts off; heavier where it runs down and to the right"""
        p = spline(self.j(pts)) if curve else np.array(self.j(pts, 0.2), float)
        im = Image.new('L', (W * SS, H * SS))
        d = ImageDraw.Draw(im)
        n = len(p)
        skip = self.rng.uniform(0.3, 0.7) if gap else -1
        for i in range(n - 1):
            u = i / max(1, n - 1)
            if gap and abs(u - skip) < gap:
                continue
            v = p[i + 1] - p[i]
            L = math.hypot(*v) + 1e-6
            nib = 0.5 + 0.5 * (v[1] * 0.8 - v[0] * 0.35) / L
            w = w0 + (w1 - w0) * max(0, nib)
            if taper:
                w *= min(1, 0.55 + 4 * min(u, 1 - u))
            q = np.linspace(p[i], p[i + 1], 1 + int(L * 2))
            for x, y in q:
                r = w * SS / 2
                d.ellipse((x * SS - r, y * SS - r, x * SS + r, y * SS + r), fill=255)
        c = np.asarray(im.resize((W, H), Image.BOX)).astype(int)
        m = c > 92
        soft = (c > 56) & ~m
        self.put(soft & (self.a[..., 3] > 0), tuple(int(k * 0.55 + 60) for k in col) if col == INK else col)
        self.put(m, col)
        if tool:
            self.lines |= m

    def wash(self, poly, tones, light=(-0.6, -0.8), k=1.0, seed=0, pool=True):
        """a watercolour wash in three flat pools of one colour: lit side, body, shadow side; it dries
        darker along its lower edge, and stops a hair short of the line on the lit side"""
        m = self.mask(poly)
        ys, xs = np.nonzero(m)
        if not len(xs):
            return m
        Y, X = np.mgrid[0:H, 0:W]
        cx, cy = xs.mean(), ys.mean()
        rx, ry = max(1, np.ptp(xs) / 2), max(1, np.ptp(ys) / 2)
        f = ((X - cx) / rx * light[0] + (Y - cy) / ry * light[1]) * k
        r2 = np.random.RandomState(seed + 5)
        g = r2.rand(H // 5 + 3, W // 5 + 3)
        nz = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
        f = f + (nz - 0.5) * 0.7
        self.put(m, tones[1])
        self.put(m & (f > 0.42), tones[0])
        self.put(m & (f < -0.36), tones[2])
        if pool:
            low = m & ~np.roll(m, -1, 0)
            self.put(low & (f < 0.3), tones[2])
        self.sil |= m
        return m


GLAZE = [(150, 184, 152), (106, 146, 122), (68, 104, 98)]
CLAY = [(250, 238, 208), (232, 212, 172), (196, 166, 128)]
INNER = [(204, 182, 142), (170, 146, 114), (120, 98, 86)]
TEA = [(214, 142, 66), (178, 100, 44), (128, 64, 36)]
GROUND = 118


def arc(cx, cy, rx, ry, a0, a1, n=16):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def draw(rock=0.0, hop=((0, 0), (0, 0), (0, 0)), drops=(), ripple=0.0, seed=1):
    """rock: the cup's tilt on its foot (radians); hop: (height, turn) of each shard; drops: (x, height) of
    tea in the air; ripple: how far a ring has run out over the puddle (0..1)"""
    s = Sheet(seed)
    s.hole = np.zeros((H, W), bool)
    s.keep = np.zeros((H, W), bool)
    cx = 58
    ca, sa = math.cos(rock), math.sin(rock)
    px = cx + (16 if rock > 0 else -16)                 # it tips over one edge of its foot
    def T(p):
        x, y = p[0] - px, p[1] - 109
        return (px + x * ca - y * sa, 109 + x * sa + y * ca)
    TT = lambda pts: [T(p) for p in pts]
    # ---- the spilt tea, run out from under the break
    pud = [(47, 114), (56, 107), (72, 107.4), (84, 113), (104, 113.6), (119, 117), (115, 121.4), (100, 122), (92, 125.4), (72, 124.4), (60, 121.6), (47, 120.6)]
    s.wash(spline(pud, closed=True), TEA, k=0.7, seed=3)
    s.pen([(47, 121), (60, 122.4), (72, 125.2), (92, 126), (100, 122.8), (115, 122), (119.6, 117.6)], 0.7, 1.4, gap=0.06)
    s.pen([(68, 121), (78, 122), (88, 121.4)], 0.6, 1.0, col=(242, 190, 112), tool=False)
    s.pen([(104, 117), (110, 116.6)], 0.6, 1.0, col=(242, 190, 112), tool=False)
    if ripple:
        s.pen(arc(86, 119.4, 5 + 13 * ripple, 1.2 + 2.4 * ripple, 200, 520, 20), 0.6, 0.9, col=(242, 190, 112), tool=False)
    s.sil[:] = False
    s.lines[:] = False
    s.pat = np.zeros((H, W), bool)
    # ---- the handle, an ear of clay
    ho = TT([(26, 62), (15, 56), (6.5, 62), (6, 74), (13, 86), (27, 91), (33, 89)])
    hi = TT([(33, 84.6), (26, 84.8), (17, 80.6), (12.4, 73), (13.4, 65.6), (19, 63.6), (26, 68)])
    m = s.wash(list(spline(ho)) + list(spline(hi)), GLAZE, seed=5)
    s.pen(ho, 1.0, 1.8); s.pen(hi, 0.9, 1.5)
    s.pen(TT([(10.4, 66), (9.6, 73), (13.6, 80)]), 0.6, 1.0, col=(196, 218, 184), tool=False)
    # ---- the bite out of the front wall, and what shows through it: the inside of the far wall
    rim = lambda a: (cx + 38 * math.cos(math.radians(a)), 49 + 10 * math.sin(math.radians(a)))
    jag = [rim(92), (cx + 2, 66), (cx - 1.6, 71), (cx + 6, 75.6), (cx + 8, 84), (cx + 15, 79.4), (cx + 20, 82.6), (cx + 23.4, 73), (cx + 30, 70), (cx + 30.6, 62.6), rim(24)]
    inner = TT(arc(cx, 49, 38, 10, 24, -268, 40)) + TT(jag)
    m = s.wash(inner, INNER, light=(0.7, 0.35), k=0.9, seed=6)
    s.hole |= m
    s.pen(TT([(cx - 27, 53.4), (cx - 10, 50.6), (cx + 12, 51), (cx + 29, 54)]), 0.6, 1.1, col=(132, 78, 48), tool=False)     # the ring old tea left
    s.pen(TT([(cx + 4, 60), (cx + 14, 61.4), (cx + 26, 59.6)]), 0.6, 1.0, col=(132, 78, 48), tool=False)
    s.pen(TT([(cx + 9, 68), (cx + 11, 74)]), 0.6, 0.9, col=(128, 104, 90), tool=False)
    s.pen(TT([(cx + 20, 66), (cx + 19, 72)]), 0.6, 0.9, col=(128, 104, 90), tool=False)
    # ---- the near wall
    left = [rim(180), (cx - 37.4, 60), (cx - 33, 76), (cx - 25, 90), (cx - 17, 98.6), (cx - 15.4, 102.4)]
    foot = [(cx - 16.6, 107), (cx - 9, 110), (cx + 9, 110), (cx + 16.6, 107)]
    right = [(cx + 15.4, 102.4), (cx + 17, 98.6), (cx + 25, 90), (cx + 33, 76), (cx + 37.4, 60), rim(0)]
    body = TT(arc(cx, 49, 38, 10, 180, 92, 14)) + TT(jag[1:]) + TT(arc(cx, 49, 38, 10, 24, 0, 5)) + list(spline(TT(right[::-1]))) + list(spline(TT(foot[::-1]))) + list(spline(TT(left[::-1])))
    m = s.wash(body, GLAZE, light=(-0.75, -0.5), k=0.95, seed=8)
    s.hole &= ~m
    s.clear(m)
    # the glaze stops short of the foot: bare clay, a thick lip of glaze above it
    ft = s.mask(TT([(cx - 15.6, 102), (cx, 104.4), (cx + 15.6, 102), (cx + 17, 107), (cx + 9, 110.6), (cx - 9, 110.6), (cx - 17, 107)])) & m
    s.put(ft, CLAY[1]); s.put(ft & (np.mgrid[0:H, 0:W][1] > cx + 6), CLAY[2])
    s.pen(TT([(cx - 15.4, 102), (cx - 7, 104), (cx + 7, 104), (cx + 15.4, 102)]), 0.8, 1.2)
    # a branch of plum brushed on in white slip, the way the potter's own hand would
    slip, slip2 = (240, 236, 210), (196, 214, 184)
    s.pen(TT([(cx - 27, 82), (cx - 21, 76), (cx - 16, 74), (cx - 8, 78), (cx - 1, 87), (cx + 7, 92)]), 0.9, 1.5, col=(48, 74, 74), tool=False)
    s.pen(TT([(cx - 18, 75), (cx - 19, 68), (cx - 15, 63)]), 0.7, 1.1, col=(48, 74, 74), tool=False)
    s.pen(TT([(cx - 4, 83), (cx - 5, 92), (cx - 9, 96)]), 0.7, 1.1, col=(48, 74, 74), tool=False)
    for fx, fy, r in ((cx - 26, 73, 4.2), (cx - 13, 66, 3.6), (cx - 11, 82, 3.4), (cx + 11, 93, 3.4)):
        for q in range(5):
            a = math.radians(-90 + 72 * q + fx * 3)
            c0 = T((fx + r * 0.66 * math.cos(a), fy + r * 0.62 * math.sin(a)))
            pet = s.mask(arc(c0[0], c0[1], r * 0.52, r * 0.52, 0, 360, 12)) & m
            s.put(pet, slip if q in (0, 1, 4) else slip2)
            s.pat |= pet
        s.put(s.mask(arc(*T((fx, fy)), 0.9, 0.9, 0, 360, 8)), (186, 88, 62))
    for bx, by in ((cx - 15, 60.4), (cx - 9.6, 97), (cx + 3.6, 94.6)):
        s.put(s.mask(arc(*T((bx, by)), 1.5, 1.5, 0, 360, 10)) & m, slip)
    # the lamp on the glaze: one long broken stroke
    s.pen(TT([(cx - 32.6, 62), (cx - 31, 70), (cx - 27.6, 78)]), 0.7, 1.4, col=(206, 226, 194), tool=False)
    # ---- cracks run on from the break
    for cr in ([(cx - 1.6, 71), (cx - 7, 73.4), (cx - 6.4, 79), (cx - 13, 87), (cx - 12, 93), (cx - 16, 97)],
               [(cx + 8, 84), (cx + 6.4, 89.6), (cx + 10.6, 95), (cx + 8.6, 101.6)],
               [(cx + 20, 82.6), (cx + 21.6, 87), (cx + 18.4, 92)],
               [(cx - 6.6, 79), (cx - 1.4, 82)], [(cx + 30.4, 68), (cx + 33.4, 71.6)]):
        s.pen(TT(cr), 0.8, 1.2, curve=False)
    # the broken edge: raw pale clay, thick, inked on both sides
    ed = TT(jag)
    s.pen([(x + 0.9, y - 1.1) for x, y in ed], 3.0, 3.4, col=CLAY[0], curve=False, tool=False, taper=False)
    s.pen([(x + 1.6, y - 0.4) for x, y in ed[4:7]], 1.0, 1.2, col=CLAY[2], curve=False, tool=False, taper=False)
    s.pen(ed, 1.0, 1.4, curve=False, taper=False)
    s.pen([(x + 1.6, y - 2.5) for x, y in ed[1:-1]], 0.6, 0.8, col=INK2, curve=False, tool=False)
    # the rim: the far lip, the near lip up to the break, a chip out of it
    before = s.lines.copy()
    s.pen(TT(arc(cx, 49, 38, 10, 180, 384, 34)), 1.0, 1.7, curve=False)
    s.pen(TT(arc(cx, 46.9, 35.4, 8.2, 196, 344, 30)), 0.6, 0.9, col=INK2, curve=False, tool=False)
    s.keep |= s.lines & ~before
    s.pen(TT(arc(cx, 49, 38, 10, 180, 92, 16)), 1.0, 1.7, curve=False)
    s.pen(TT(arc(cx, 51.4, 37.2, 10, 172, 98, 16)), 0.7, 1.1, col=(206, 226, 194), curve=False, tool=False)
    s.pen(TT(left), 1.1, 1.9); s.pen(TT(right), 1.1, 2.0)
    s.pen(TT([(cx - 15.4, 102.4)] + foot + [(cx + 15.4, 102.4)]), 1.1, 1.9)
    # ---- the shards: curved bits of wall, glazed outside, raw clay where they broke
    def shard(ox, oy, h, r, outer, broken, sd, flower=None):
        c, q = math.cos(r), math.sin(r)
        S = lambda p: (ox + p[0] * c - p[1] * q, oy - h + p[0] * q + p[1] * c)
        O, B = [S(p) for p in outer], [S(p) for p in broken]
        poly = list(spline(O)) + B
        mm = s.wash(poly, GLAZE, seed=sd)
        s.clear(mm); s.hole &= ~mm; s.keep &= ~mm
        if flower:
            for k in range(5):
                a = math.radians(-90 + 72 * k + math.degrees(r)); f = S(flower)
                pet = s.mask(arc(f[0] + 2.2 * math.cos(a), f[1] + 1.7 * math.sin(a), 1.6, 1.4, 0, 360, 10)) & mm
                s.put(pet, slip); s.pat |= pet
            s.put(s.mask(arc(*S(flower), 0.9, 0.9, 0, 360, 8)), (186, 88, 62))
        s.pen([(x, y - 1.2) for x, y in B], 2.2, 2.6, col=CLAY[0], curve=False, tool=False, taper=False)
        s.pen(O, 1.0, 1.7)
        s.pen([O[-1]] + B + [O[0]], 1.0, 1.7, curve=False)
    shard(103, 112, hop[0][0], -0.10 + hop[0][1], [(-15, 1), (-9, -6.6), (2, -9.4), (13, -5.4)], [(15, 1), (9, 0.4), (6, 5.6), (-1, 3), (-5, 6.4), (-10, 3.4)], 11, (-0.4, -3.4))
    shard(83, 120, hop[1][0], 0.2 + hop[1][1], [(-7, 1), (-2, -4.4), (5, -4)], [(7.4, 1), (1, 3.4)], 12)
    shard(33, 118.4, hop[2][0], -0.2 + hop[2][1], [(-5, 1.4), (0, -3.4), (5, -1)], [(4, 2.6)], 13)
    # ---- the table: a few dry strokes
    g0 = s.lines.copy()
    s.pen([(6, 121), (18, 120.4), (26, 121.2)], 0.7, 1.4)
    s.pen([(38, 126.6), (52, 127.4), (64, 128)], 0.7, 1.3)
    s.pen([(98, 127), (112, 126.4), (122, 125.6)], 0.7, 1.3)
    s.ground = s.lines & ~g0
    # ---- tea in the air
    for x, h in drops:
        if h > 0.5:
            s.put(s.mask([(x, 119 - h - 3), (x + 1.7, 119 - h), (x, 119 - h + 1.8), (x - 1.7, 119 - h)]), TEA[1])
            s.pen([(x, 119 - h - 3.4), (x + 1.9, 119 - h), (x, 119 - h + 2), (x - 1.9, 119 - h), (x, 119 - h - 3.4)], 0.6, 0.8, curve=False, tool=False)
    return s


def frames():
    """3 resting drawings, then the thump of the page: the cup rocks on its foot (a damped spring with a
    knock each time it passes upright), the shards hop, bounce and lie still, tea jumps and falls back"""
    out = [draw(seed=31 + k) for k in range(REST)]
    a, av = 0.0, 1.9
    sh = [[0, 62, 0, 2.4], [0, 92, 0, -5.0], [0, 78, 0, 4.0]]
    dr = [[76, 0, -16, 118], [90, 0, 9, 138], [99, 0, 22, 96]]
    n, dt = 40, 1 / FPS / 40
    for i in range(ACT):
        for _ in range(n):
            av += (-240 * a - 3.0 * av) * dt
            b = a + av * dt
            if a * b < 0:
                av *= 0.72                             # the foot knocks flat on the table
            a = b
            for q in sh:
                q[1] -= 520 * dt; q[0] += q[1] * dt
                q[2] += q[3] * dt
                if q[0] < 0:
                    q[0] = 0; q[1] = -q[1] * 0.42 if q[1] < -12 else 0; q[3] *= -0.4
                if q[0] == 0:
                    q[3] += (-300 * q[2] - 16 * q[3]) * dt
            for d in dr:
                d[3] -= 520 * dt; d[1] += d[3] * dt; d[0] += d[2] * dt
        k = min(1, (ACT - 1 - i) / 3)
        out.append(draw(a * k, [(q[0] * k, q[2] * k) for q in sh], [(d[0], d[1]) for d in dr], max(0, min(1, (i - 4) / 5)) % 1, seed=50 + i))
    return out


def strip():
    fr = frames()
    a = np.zeros((OUT_H, W * len(fr), 4), np.uint8)
    for i, s in enumerate(fr):
        a[:, i * W:(i + 1) * W] = s.a[TOP:TOP + OUT_H]
    return a


def tooling(w, h):
    """the same cup for the cover, in solid gold leaf: the forms are laid in gilt and parted by the bare
    leather of the pen lines; the inside of the cup and the break are only leather"""
    s = draw(seed=5)
    t = s.sil | s.lines
    core = t.copy()
    for _ in range(3):
        e = core.copy()
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            e &= np.roll(core, d, ax)
        core = e
    g = (t & ~(s.lines & core) & ~s.hole) | s.keep | s.ground
    ring = s.pat.copy()
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        ring |= np.roll(s.pat, d, ax)
    g &= ~(ring & ~s.pat & ~s.hole)                    # each blossom parted from the glaze by a hair of leather
    m = np.zeros((h, w), bool)
    x0 = (w - W) // 2
    m[:OUT_H, x0:x0 + W] = g[TOP:TOP + OUT_H]
    return m


if __name__ == '__main__':
    import sys
    a = strip()
    n = a.shape[1] // W
    Hh = OUT_H
    o = Image.new('RGB', (W * 6, Hh * 3), (242, 228, 192))
    im = Image.fromarray(a)
    for i in range(n):
        f = im.crop((i * W, 0, (i + 1) * W, Hh)); o.paste(f, ((i % 6) * W, (i // 6) * Hh), f)
    o.resize((W * 12, Hh * 6), 0).save(sys.argv[1] + 'cup_strip.png')
    f = Image.new('RGB', (W * 2, Hh), (242, 228, 192)); g = im.crop((0, 0, W, Hh)); f.paste(g, (0, 0), g)
    t = tooling(W, Hh); b = np.array(f); b[:, W:] = (96, 40, 34); b[:, W:][t] = (226, 180, 84)
    Image.fromarray(b).resize((W * 10, Hh * 5), 0).save(sys.argv[1] + 'cup_big.png')
