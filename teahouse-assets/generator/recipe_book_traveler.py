"""The title device: a hooded traveller on the road, staff and lantern in hand, drawn with a pen and
washed in watercolour for the title page (a strip: resting line variants, then a gust that lifts the
cloak and swings the lantern), and run as one-line gilt tooling on the cover.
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


def draw(gust=0.0, lan=0.0, bob=0.0, fl=0, seed=1, hem=0.0):
    """gust: how far the cloak streams back (0..1.3); lan: the lantern's swing in radians; bob: the body's
    dip as it leans into the wind; fl: which flame; hem: the ripple running along the hem"""
    s = Sheet(seed)
    g = gust
    lean = 1.8 * g
    B = lambda x, y: (x + lean * (118 - y) / 90, y + bob * (118 - y) / 90)
    rip = lambda p: 2.6 * g * math.sin(hem * 6.283 + p)
    GREEN = [(126, 146, 104), (86, 110, 82), (54, 74, 66)]
    BROWN = [(186, 142, 96), (146, 102, 70), (98, 64, 52)]
    RED = [(206, 104, 78), (170, 66, 56), (114, 42, 48)]
    # ---- the road: a few dry strokes and grass
    s.wash([(16, 121), (44, 118), (86, 118.5), (112, 121), (98, 125), (60, 126), (28, 125)], [(222, 200, 154), (208, 182, 136), (186, 156, 114)], pool=False, seed=3)
    s.sil[:] = False                                   # (the road is not part of the figure)
    # ---- the staff (behind the hand)
    top, foot = B(94, 15), (87.5, 121)
    staff = [top, B(92.6, 44), B(90.6, 78), foot]
    # ---- the far leg and boot
    s.wash(spline([(70, 98), (78, 98), (80, 108), (82, 114), (90, 117), (90, 120.5), (74, 120.5), (72, 110)], closed=True), BROWN, seed=9)
    s.pen([(78, 99), (79.6, 108), (82, 113.6), (88, 115.6), (90.4, 118.6), (88.5, 120.8), (74, 120.8)])
    # ---- the near leg, stepping off behind
    s.wash(spline([(48, 98), (58, 98), (55, 108), (52, 114), (54, 119), (50, 121), (40, 118.5), (43, 111)], closed=True), BROWN, seed=4)
    s.pen([(47, 99), (44, 109), (40.4, 115.4), (40, 118.6), (50, 121.2), (54.4, 119)])
    s.pen([(43.4, 111.4), (52.8, 113.8)], 0.8, 1.0)
    # ---- the bedroll on the back
    roll = [B(27 - g, 54), B(33 - g, 46), B(42, 46), B(45, 54), B(41, 63), B(31 - g, 63)]
    s.wash(spline(roll, closed=True), RED, seed=8)
    s.pen(roll + [roll[0]])
    s.pen([B(34 - g, 51), B(37 - g, 50.6), B(38 - g, 54), B(35 - g, 57), B(31.6 - g, 54.6), B(33 - g, 49.8)], 0.7, 1.0)
    # ---- the cloak: narrow at the shoulders, blown back in a long tail
    t = 15 * g
    cloak = [B(48, 42), B(41, 54), B(36 - t * 0.2, 70 + rip(0)), B(30 - t * 0.6, 86 + rip(1)), (22 - t, 101 - 6 * g + rip(2.2)),
             (31 - t * 0.7, 103 - 4 * g + rip(3)), (38 - t * 0.4, 107.5 - 2 * g + rip(4)), (47 - t * 0.2, 105 + rip(5)), (57, 109.5), (66, 106.5), (75, 109), (82, 104.5), B(82, 88), B(80, 70), B(78, 54), B(72, 43)]
    cp = spline(cloak, closed=True)
    m = s.wash(cp, GREEN, k=0.9, seed=2)
    s.clear(m)
    s.pen(cloak[:5])
    s.pen(cloak[4:12], 0.9, 1.4)
    s.pen(cloak[11:])
    # its folds fall from the shoulder and fan to the hem
    for a, b, c in (((46, 58), (41 - t * 0.2, 80), (32 - t * 0.7, 99 - 4 * g + rip(3))), ((53, 62), (51, 84), (47 - t * 0.2, 101 + rip(5))), ((61, 74), (61, 90), (57.4, 105)), ((71, 80), (72, 92), (75, 105))):
        s.pen([B(*a), B(*b), c], 0.7, 1.35, gap=0.05)
    s.pen([B(49, 70), B(47, 80), (43 - t * 0.3, 92)], 0.6, 0.9, col=INK2, tool=False)
    s.pen([B(66, 84), B(66.4, 92), (66, 100)], 0.6, 0.9, col=INK2, tool=False)
    # the opening of the cloak: a tunic, a belt, the strap of a satchel
    tun = [B(70, 52), B(78, 56), B(80, 72), (81, 92), (76, 97), (71, 92), B(70, 74)]
    m = s.wash(spline(tun, closed=True), [(224, 204, 160), (202, 174, 128), (160, 126, 92)], seed=6)
    s.clear(m)
    s.pen([B(70, 52), B(69.6, 72), (71, 91), (76, 97.4), (81.4, 92)], 0.9, 1.6)
    s.pen([B(70.4, 73.4), B(80, 72)], 1.8, 2.2, taper=False)
    s.pen([B(73.6, 78), (74, 90)], 0.6, 0.9, col=INK2, tool=False)
    # ---- the satchel at the hip
    sat = [B(50, 72), B(65, 74), B(65.6, 85), B(62, 88), B(51, 86.6), B(48.4, 82)]
    m = s.wash(spline(sat, 6, closed=True), BROWN, seed=12)
    s.clear(m)
    s.pen(sat + [sat[0]], 0.9, 1.6)
    s.pen([B(49.4, 77), B(57, 81.4), B(65.4, 78.6)], 0.8, 1.2)
    s.put(s.mask([B(56, 80), B(58.8, 80), B(58.8, 83), B(56, 83)]), (226, 178, 88))
    s.pen([B(51, 72), B(60, 58), B(68, 48)], 1.1, 1.5, col=INK)
    # ---- the staff, and the arm that holds it
    im = np.zeros((H, W), bool)
    p = spline(staff)
    nrm = [(q[0] - 1.1, q[1]) for q in p] + [(q[0] + 1.3, q[1]) for q in p[::-1]]
    m = s.wash(nrm, [(206, 164, 108), (170, 124, 80), (112, 76, 58)], light=(-1, 0), seed=7)
    s.clear(m)
    s.pen([(x + 1.6, y) for x, y in staff], 0.9, 1.5)
    s.pen([(x - 1.4, y) for x, y in staff], 0.7, 0.9, gap=0.06)
    # the crook at its head, bent over to carry the lantern
    hk = [top, B(94.6, 10), B(98.4, 7.6), B(102.6, 9.6), B(103.4, 14)]
    s.pen(hk, 2.0, 2.4, col=INK)
    s.pen([(x - 0.4, y + 0.2) for x, y in hk[1:4]], 0.7, 0.7, col=(170, 124, 80), tool=False)
    arm = [B(75, 52), B(83, 57), B(92, 57.4), B(94.6, 60.4), B(92, 64.6), B(83, 66.4), B(75, 65)]
    m = s.wash(spline(arm, closed=True), GREEN, seed=13)
    s.clear(m)
    s.pen([B(76, 52.4), B(83, 57), B(91, 57.2)], 0.9, 1.5)
    s.pen([B(91.4, 65), B(83, 66.8), B(77, 66)], 1.0, 1.8)
    s.pen([B(82, 60), B(86, 62.6)], 0.6, 0.9, col=INK2, tool=False)
    fist = [B(90.4, 57), B(94.4, 56.6), B(96.4, 60), B(95, 64.4), B(91, 64.6), B(89.6, 61)]
    m = s.wash(spline(fist, closed=True), [(240, 204, 160), (222, 170, 126), (178, 118, 92)], seed=14)
    s.clear(m)
    s.pen(fist + [fist[0]], 0.8, 1.4)
    s.pen([B(92, 59.6), B(95.6, 59.6)], 0.6, 0.8)
    s.pen([B(91.8, 62), B(95.4, 62)], 0.6, 0.8)
    # ---- the hood: a deep cowl with a drooping point behind, the face lost in its shadow
    cape = [B(46, 45), B(52, 38), B(74, 39), B(81, 47), B(80, 54), B(70, 57.4), B(56, 57), B(44, 53)]
    m = s.wash(spline(cape, closed=True), GREEN, seed=15)
    s.clear(m)
    s.pen([cape[0], cape[7], cape[6], cape[5], cape[4], cape[3]], 1.0, 1.7)
    q = 5 * g
    hood = [B(50, 44), B(46, 34), B(44 - q * 0.2, 27), B(36 - q, 25.6 - q * 0.8 + rip(1) * 0.3), B(43 - q * 0.3, 18), B(53, 10), B(64, 7), B(74, 10.6), B(80, 19), B(82, 29), B(79, 39), B(73, 45.6), B(62, 48)]
    m = s.wash(spline(hood, closed=True), GREEN, k=0.8, seed=16)
    s.clear(m)
    s.pen(hood[12:] + hood[:4], 1.0, 1.9)
    s.pen(hood[3:9], 1.0, 1.7)
    s.pen(hood[8:], 1.0, 1.9)
    # the opening, turned toward the light he carries
    face = [B(66, 17), B(74, 15.4), B(79.6, 23), B(80.6, 31), B(77.4, 39), B(71, 43), B(64.6, 38), B(62.4, 28)]
    m = s.mask(spline(face, closed=True))
    s.put(m, (50, 36, 44)); s.clear(m); s.face = m
    # what the lantern finds of the face: the nose, a cheek, the mouth over a beard
    chk = s.mask(spline([B(71, 27), B(75.6, 26), B(80, 31.6), B(77, 33.4), B(77, 36), B(73, 36.4), B(70.6, 32)], closed=True))
    s.put(chk & m, (206, 146, 108)); s.lit = chk & m
    s.put(s.mask(spline([B(75, 27), B(77, 27.6), B(80.4, 31.8), B(77, 33)], closed=True)) & m, (240, 196, 146))
    s.put(s.mask(spline([B(68, 35), B(72.6, 36), B(77.6, 36), B(77, 39.6), B(72, 43.4), B(67.4, 40)], closed=True)) & m, (128, 112, 104))
    s.pen([B(72.6, 38), B(74, 41.6)], 0.6, 0.8, col=(84, 68, 70), tool=False)
    s.put(s.mask([B(73, 28.4), B(76, 28.4), B(76, 29.8), B(73, 29.8)]), INK)
    s.pen(face[:5], 0.9, 1.5)
    s.pen([face[0], face[7], face[6], face[5], face[4]], 1.0, 1.8)
    s.pen([B(63.4, 13.4), B(58.4, 21), B(57.6, 31), B(60, 41)], 0.7, 1.2, gap=0.05)
    s.pen([B(52, 19), B(49.4, 26), B(50.6, 34)], 0.6, 0.9, col=INK2, tool=False)
    # the clasp
    cl = s.mask(spline([B(70.6, 46.8), B(73, 45.4), B(75.4, 47), B(74.6, 50), B(71.6, 50)], closed=True))
    s.put(cl, (230, 182, 92))
    s.pen([B(70.4, 47), B(73, 45), B(75.8, 47.2), B(74.6, 50.4), B(71.2, 50.2), B(70.4, 47)], 0.7, 1.0)
    # ---- the lantern, hung from the crook, swinging on its ring
    ox, oy = hk[-1]
    ca, sa = math.cos(lan), math.sin(lan)
    L = lambda x, y: (ox + x * ca + y * sa, oy - x * sa + y * ca)
    s.pen([L(0, 0), L(-2.6, 3), L(0, 6), L(2.6, 3), L(0, 0)], 0.8, 1.0)
    s.glass = s.wash([L(-6, 10.4), L(6, 10.4), L(5.4, 24), L(-5.4, 24)], [(255, 238, 176), (250, 206, 112), (232, 158, 76)], pool=False, seed=20 + fl)
    k = (0, 0.9, -0.8)[fl % 3]
    s.flame = s.mask(spline([L(-2.6, 22), L(-2.6, 18), L(k, 12.4 + abs(k)), L(2.6, 18), L(2.6, 22)], closed=True))
    s.put(s.mask(spline([L(-2.2, 21.6), L(-2.4, 18), L(k, 12.4 + abs(k)), L(2.4, 18), L(2.2, 21.6)], closed=True)), (232, 112, 52))
    s.put(s.mask(spline([L(-1, 21.6), L(-1.1, 19), L(k * 0.4, 16), L(1.2, 19), L(1, 21.6)], closed=True)), (255, 246, 206))
    s.wash([L(-7.4, 10.8), L(-3, 6), L(3, 6), L(7.4, 10.8)], BROWN, seed=21)
    s.wash([L(-6.6, 23.6), L(6.6, 23.6), L(6, 26.8), L(-6, 26.8)], BROWN, seed=22)
    s.pen([L(-7.6, 10.8), L(-3, 6), L(3, 6), L(7.6, 10.8), L(-7.6, 10.8)], 0.9, 1.4, curve=False)
    s.pen([L(-6, 11), L(-5.6, 24)], 0.9, 1.1); s.pen([L(6, 11), L(5.6, 24)], 1.0, 1.5)
    s.pen([L(-6.8, 23.8), L(6.8, 23.8), L(6.2, 27), L(-6.2, 27), L(-6.8, 23.8)], 0.9, 1.4, curve=False)
    # ---- the ground under him, and grass bent the way the wind goes
    s.pen([(14, 122.6), (34, 121.6), (60, 122.8), (84, 121.8)], 0.7, 1.5, gap=0.05)
    s.pen([(92, 122.2), (104, 121.6), (114, 122.8)], 0.7, 1.2)
    s.pen([(46, 126.6), (58, 127.2), (72, 126.4)], 0.6, 1.0, col=INK2, tool=False)
    for x, h in ((21, 7), (24, 10), (27.4, 6), (101, 6), (104.6, 9), (108, 6)):
        s.pen([(x, 122), (x - 1 - 1.6 * g, 122 - h * 0.6), (x - 2.4 - 4.4 * g, 122 - h * (1 - 0.18 * g))], 0.8, 1.2, col=(72, 92, 62) if x < 90 else (96, 104, 62), tool=False)
    return s


def frames():
    """3 resting drawings, then the gust: the air goes slack (anticipation), the wind hits, the cloak
    streams and the lantern swings on a damped spring until both settle"""
    out = [draw(0, 0.0, 0, k, seed=31 + k) for k in range(REST)]
    c, cv, l, lv, dt = 0.0, 0.0, 0.0, 0.0, 1 / FPS / 24
    for i in range(ACT):
        for _ in range(24):
            wind = -0.25 if i < 2 else 1.25 if i < 6 else 0.0
            cv += (70 * (wind - c) - 7.5 * cv) * dt; c += cv * dt
            lv += (-95 * l - 3.6 * lv - 34 * max(0, wind)) * dt; l += lv * dt
        k = min(1, (ACT - 1 - i) / 3)
        out.append(draw(c * k, l * k, 0.8 * max(0, c) * k, i, seed=50 + i, hem=-i * 0.27))
    return out


def strip():
    fr = frames()
    a = np.zeros((H, W * len(fr), 4), np.uint8)
    for i, s in enumerate(fr):
        a[:, i * W:(i + 1) * W] = s.a
    return a


def tooling(w, h):
    """the same figure for the cover, in solid gold leaf: the forms are laid in gilt and parted by the
    bare leather of the pen lines; inside the hood there is only leather, and what the lantern finds"""
    s = draw(0.45, -0.12, 0, 0, seed=5, hem=0.3)
    t = s.sil | s.lines
    core = t.copy()
    for _ in range(3):
        e = core.copy()
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            e &= np.roll(core, d, ax)
        core = e
    ground = np.zeros((H, W), bool)
    ground[121:] = True
    g = (t & ~(s.lines & core) & ~s.face & ~(s.glass & ~s.lines)) | s.lit | s.flame | (s.lines & ground)
    m = np.zeros((h, w), bool)
    y0, x0 = max(0, (h - H) // 2), max(0, (w - W) // 2)
    m[y0:y0 + H, x0:x0 + W] = g[:h, :w]
    return m


if __name__ == '__main__':
    import sys
    a = strip()
    n = a.shape[1] // W
    o = Image.new('RGB', (W * 6, H * 3), (242, 228, 192))
    im = Image.fromarray(a)
    for i in range(n):
        f = im.crop((i * W, 0, (i + 1) * W, H)); o.paste(f, ((i % 6) * W, (i // 6) * H), f)
    o.resize((W * 12, H * 6), 0).save(sys.argv[1] + 'trav_strip.png')
    f = Image.new('RGB', (W * 2, H), (242, 228, 192)); g = im.crop((0, 0, W, H)); f.paste(g, (0, 0), g)
    t = tooling(W, H); b = np.array(f); b[:, W:] = (96, 40, 34); b[:, W:][t] = (226, 180, 84)
    Image.fromarray(b).resize((W * 12, H * 6), 0).save(sys.argv[1] + 'trav_big.png')
