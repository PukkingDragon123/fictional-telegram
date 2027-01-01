"""Polish pass over the remade teahouse rooms: cloths for the tables, a real chalk drawing on the board,
no smoke slab over the arch, the hole in the planks mended, the stuck-on moss tufts gone.

    python room_polish.py          paint everything into remake/ (safe to run again: works from remake/parts/unpolished)
    python remake_merge.py --quick then merges and relights
"""
import json, math, os, random, shutil
import numpy as np
from PIL import Image
from pixel import PAL

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(os.path.dirname(HERE), 'remake')
KEEP = os.path.join(R, 'parts', 'unpolished')
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
N = 24                                                    # frames of a cloth's loop, at 10 fps


def original(rel):
    """The art as it was before this pass (kept aside the first time)."""
    dst = os.path.join(KEEP, rel.replace('/', '__'))
    if not os.path.exists(dst):
        os.makedirs(KEEP, exist_ok=True)
        shutil.copy(os.path.join(R, rel), dst)
    return np.array(Image.open(dst).convert('RGBA'))


def save(a, rel):
    os.makedirs(os.path.dirname(os.path.join(R, rel)), exist_ok=True)
    Image.fromarray(a).save(os.path.join(R, rel), optimize=True)


# ------------------------------------------------------------------------------------------------- cloth
LINEN = [(74, 50, 58), (110, 82, 78), (150, 122, 102), (190, 164, 130), (220, 200, 162), (242, 230, 200)]
INDIGO = [(18, 20, 42), (28, 36, 70), (42, 58, 104), (64, 88, 140), (98, 124, 172), (140, 164, 200)]
THREAD = {                                                # thread colours from shadow to light, per cloth ramp step
    'r': [(60, 18, 30), (92, 26, 36), (128, 38, 42), (164, 52, 46), (194, 74, 56), (216, 104, 76)],
    'g': [(20, 42, 38), (30, 66, 52), (42, 92, 66), (58, 120, 80), (88, 150, 96), (126, 180, 122)],
    'y': [(80, 50, 30), (118, 78, 36), (160, 112, 44), (202, 150, 58), (230, 184, 88), (250, 220, 140)],
    'b': INDIGO, 'w': LINEN}
# one repeat of the border: a camellia between two leaves, then a diamond
FLOWER = ['.........r.........',
          '.......rrrrr.......',
          '..g...rrwrwrr...g..',
          '.ggg..rwryrwr..ggg.',
          'gg.gg.rrywyrr.gg.gg',
          '.ggggg.wryrw.ggggg.',
          '...g.ggrrrrrgg.g...',
          '......ggrrrgg......',
          '.........g.........']
DIAMOND = ['.....b.....',
           '....bbb....',
           '...bb.bb...',
           '..bb.r.bb..',
           '.bb.ryr.bb.',
           '..bb.r.bb..',
           '...bb.bb...',
           '....bbb....',
           '.....b.....']
GAP = 3
MOTIF = [a + '.' * GAP + b + '.' * GAP for a, b in zip(FLOWER, DIAMOND)]


def stitch(u, v, width, hang, dark):
    """The thread at cloth point u (from the left edge), v rows below the table's front edge; None = bare cloth."""
    line = 'y' if dark else 'b'
    if v < 0:
        return None
    if v in (2, hang - 4):
        return line
    if v in (4, hang - 6):
        return line if u % 4 < 2 else None                # a running stitch inside each line
    top = (2 + hang - 4 - 9) // 2 + 1
    if top <= v < top + 9:
        per = len(MOTIF[0])
        n = (width - len(FLOWER[0]) - 8) // per           # whole repeats, a flower at each end
        x0 = (width - (n * per + len(FLOWER[0]))) // 2
        k = u - x0
        if 0 <= k < n * per + len(FLOWER[0]):
            ch = MOTIF[v - top][k % per]
            if dark and ch == 'b':
                ch = 'w'
            return None if ch == '.' else ch
    return None


def sway(seed):
    """A light draught on a hanging hem: a damped spring pushed by two soft gusts, run until it repeats."""
    x = v = 0.0
    out = []
    for k in range(N * 6 * 10):
        t = (k / 10 % N) / N
        push = 2.2 * math.exp(-((t - 0.16) / 0.05) ** 2) - 1.3 * math.exp(-((t - 0.60) / 0.06) ** 2)
        v += (push * 60 - 38 * x - 3.0 * v) / 100
        x += v / 100
        if k % 10 == 0:
            out.append(x)
    return np.array(out[-N:])


def cloth(x0, x1, yb, yf, bl, br, hang, dark=False, seed=1):
    """Frames of a cloth over a table: front edge x0..x1 at row yf, back edge bl..br at row yb, hanging `hang`."""
    ramp = np.array(INDIGO if dark else LINEN)
    rng = np.random.default_rng(seed)
    w, top, pad = x1 - x0, yf - yb, 6
    H, W = top + hang + 8, max(x1, br) - min(x0, bl) + pad * 2
    ox = min(x0, bl) - pad
    # the folds: where each pleat of the hang stands, uneven as real cloth
    c, folds = rng.uniform(3, 8), []
    while c < w:
        folds.append((c, rng.uniform(3.2, 5.5), rng.uniform(0.6, 1.0)))
        c += rng.uniform(13, 23)
    sw = sway(seed)
    creases = [round(w * f) for f in (0.25, 0.5, 0.75)]
    wr = [(rng.uniform(0.05, 0.95), rng.uniform(0.1, 0.9), rng.uniform(-0.5, 0.5), rng.uniform(14, 34)) for _ in range(9)]
    out = []
    for f in range(N):
        a = np.zeros((H, W, 4), np.uint8)

        def put(x, y, col, al=255):
            if 0 <= y < H and 0 <= x - ox < W:
                a[y, x - ox] = (*[int(q) for q in col], al)
        # ---- lying on the table
        for y in range(top):
            s = (y + 0.5) / top
            l, r = bl + (x0 - bl) * s, br + (x1 - br) * s
            for x in range(round(l), round(r)):
                u = (x + 0.5 - l) / (r - l) * w
                lv = (1.75 if dark else 4.5) - 0.35 * (1 - s)
                for cr in creases:                        # pressed fold lines: a lit side and a shaded side
                    d = u - cr
                    lv += 0.55 * (-1.3 < d <= 0) - 0.75 * (0 < d < 1.3)
                if abs(y - top * 0.42) < 0.5:
                    lv -= 0.6
                for (wu, wv, sl, ln) in wr:               # soft wrinkles
                    d = (u - wu * w)
                    if abs(d) < ln and abs(y - (wv * top + d * sl * 0.3)) < 0.9:
                        lv -= 0.7 * (1 - abs(d) / ln)
                if (x * 3 + y * 5) % 11 == 0:             # the weave
                    lv -= 0.25
                i = int(np.clip(math.floor(lv + BAYER[y % 4, x % 4] * 0.22), 0, 5))
                col = ramp[i]
                e = min(u, w - u)
                th = None
                if 3 <= e < 4.6 or abs(y - (top - 4)) < 0.5 and e > 3 or abs(y - 2) < 0.5 and e > 3:
                    th = 'y' if dark else 'b'
                elif 6 <= e < 7.6 and y % 3 and 3 < y < top - 5:
                    th = 'r'
                if th:
                    col = THREAD[th][min(5, i + 2 * dark)]
                put(x, y, col)
        # ---- hanging over the front
        for x in range(x0, x1):
            u = x - x0 + 0.5
            fold = sum(st * math.exp(-((u - c0) / wd) ** 2) for c0, wd, st in folds)
            edge = min(u, w - u)
            hem = hang - 2 + round(1.9 * fold + (1.5 if edge < 5 else 0))
            for v in range(hem):
                dep = v / hang
                mv = sw[(f - int(u / 30)) % N] * dep ** 1.4 * 1.9          # the hem swings, a beat later along the cloth
                uu = u - mv
                lit = 0.0
                for c0, wd, st in folds:                  # each pleat is a round ridge: lit left, dark right
                    d = (uu - c0) / wd
                    if abs(d) < 2.6:
                        lit += st * (-d * math.exp(-d * d)) * 3.9 * (0.35 + 0.75 * dep)
                lv = (2.35 if dark else 3.55) + lit - 0.35 * dep
                lv += 1.3 * (v == 0) + 0.5 * (v == 1)      # the edge of the table catches the light
                i = int(np.clip(math.floor(lv + BAYER[v % 4, x % 4] * 0.45), 0, 5))
                col = ramp[i]
                cu = int(math.floor(uu))
                th = stitch(cu, v, w, hang, dark)
                if th is None and (3 <= min(cu, w - 1 - cu) < 4) and v > 2:
                    th = 'y' if dark else 'b'
                if th:
                    col = THREAD[th][min(5, i + 2 * dark)]
                if v == hem - 1:
                    col = ramp[max(0, i - 2)]
                put(x, top + v, col)
            # the fringe: knotted threads, three pixels apart, free at the end
            if int(u) % 3 != 2:
                ln = 4 + (int(u) // 3 % 3 == 1)
                kick = sw[(f - int(u / 30) - 1) % N] * 2.3
                for q in range(ln):
                    xx = x + round(kick * (q / ln) ** 1.3)
                    i = (4 if int(u) % 3 == 0 else 2) - (q > 2)
                    put(xx, top + hem + q, THREAD['y'][i] if dark else ramp[i])
        # a dark edge where it meets the table, so that it lies on the wood and does not float
        sol = a[..., 3] == 255
        ys, xs = np.nonzero(sol[:top])
        for y in range(top):
            row = np.nonzero(sol[y])[0]
            if len(row):
                for k, al in ((1, 120), (2, 60)):
                    if row[-1] + k < W:
                        a[y, row[-1] + k] = (24, 12, 22, al)
                a[y, row[0] - 1] = (24, 12, 22, 70)
        sh = np.zeros_like(sol)                            # its shadow on what stands behind the hem
        sh[2:, 1:] = sol[:-2, :-1]
        sh[:top] = False
        a[sh & (a[..., 3] == 0)] = (24, 12, 22, 110)
        out.append(a)
    return ox, yb, out


CLOTHS = [  # name, room, x0, x1, yb, yf, bl, br, hang, dark, what
    ('cloth_prep_table', 1, 284, 584, 263, 294, 289, 549, 28, False,
     'Linen cloth on the work table: camellias and diamonds stitched along the border, a knotted fringe'),
    ('cloth_counter', 2, 800, 1116, 267, 304, 812, 1104, 30, True,
     'Indigo runner on the counter in front of the big window, camellia border and a gold fringe'),
    ('cloth_bell', 3, 1672, 1784, 267, 304, 1676, 1770, 30, False,
     'Small linen cloth under the brass bell')]


# ------------------------------------------------------------------------------------------------- repairs
def mend_shell(rel):
    a = original(rel)
    a[222:240, 474:514] = a[222:240, 414:454]               # the hole in the planks: the same board, whole
    a[222:240, 884:917] = a[222:240, 948:981]
    a[222:240, 1664:1700] = a[222:240, 1604:1640]
    c = a[..., :3].astype(int)
    green = (c[..., 1] > c[..., 0] + 3) & (c[..., 1] > c[..., 2] + 2)
    straw = (c[..., 0] > 150) & (c[..., 1] > 110)
    for (x0, x1) in ((54, 586), (694, 1226), (1334, 1866)):
        box = np.zeros(green.shape, bool)
        box[206:272, x0:x1] = True
        box[190:197, x0:x1] = True
        m = (green | straw & np.roll(green, 2, 0) | straw & np.roll(green, -2, 0) | straw & np.roll(green, -4, 0)) & box
        for y in range(190, 272):
            xs = np.nonzero(m[y])[0]
            if not len(xs):
                continue
            for run in np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1):
                l, r = run[0] - 1, run[-1] + 1
                for x in run:                              # the grain runs on from both sides to the middle
                    k = (l - (x - l) + 1) if x - l <= r - x else (r + (r - x) - 1)
                    k = int(np.clip(k, x0, x1 - 1))
                    a[y, x] = a[y, k] if not m[y, k] else a[y, l if x - l <= r - x else r]
    save(a, rel)


def clear_smoke():
    """The fire's smoke was a flat grey slab drawn across the keystone: the chimney takes it."""
    rel = 'props/room1/furnace_fire_sheet.png'
    a = original(rel)
    c = a[..., :3].astype(int)
    rows = np.arange(a.shape[0])[:, None]
    grey = (np.ptp(c, axis=-1) < 34) & (c[..., 2] >= c[..., 0])
    a[(rows < 34) | (rows < 84) & grey & (c.sum(-1) > 90)] = 0
    a[(rows < 84) & (a[..., 3] < 255)] = 0
    for f in range(a.shape[1] // 180):                     # fill what was behind it with the dark of the flue
        fr = a[:, f * 180:f * 180 + 180]
        ys, xs = np.nonzero(fr[34:84, 36:146, 3] == 0)
        ok = ys + 34 > 34 + 24 * (1 - np.sqrt(np.clip(1 - ((xs + 36 - 91) / 57.0) ** 2, 0, 1)))
        fr[ys[ok] + 34, xs[ok] + 36] = (20, 11, 18, 255)
    save(a, rel)
    save(a[:, :180], 'props/room1/furnace_fire.png')


# ------------------------------------------------------------------------------------------------- the board
def board():
    rel = 'props/room1/recipe_board.png'
    a = original(rel)
    h, w = a.shape[:2]
    c = a[..., :3].astype(int)
    slate = (c[..., 2] > c[..., 0] + 20) & (a[..., 3] == 255)
    ys, xs = np.nonzero(slate)
    X0, X1, Y0, Y1 = np.percentile(xs, 1), np.percentile(xs, 99), np.percentile(ys, 1), np.percentile(ys, 99)
    X0, X1, Y0, Y1 = int(X0), int(X1), int(Y0), int(Y1)
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.array([(16, 34, 48), (20, 44, 58), (27, 55, 68), (36, 68, 79)])
    v = 1.35 + 0.55 * np.sin((xx * 0.5 + yy * 1.5) / 17.0) * np.sin((xx - yy * 2) / 61.0)     # wide wipes of the sponge
    v -= 0.9 * np.clip(1 - np.minimum(np.minimum(xx - X0, X1 - xx), yy - Y0) / 9.0, 0, 1)
    i = np.clip(np.floor(v + np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * 0.8), 0, 3).astype(int)
    ins = np.zeros((h, w), bool)
    ins[Y0:Y1 + 1, X0:X1 + 1] = True
    ins &= slate
    a[ins, :3] = base[i][ins]
    for x0, src in ((0, 0), (w - 17, w - 17)):             # brass on the lower corners too, where moss sat in lumps
        g = a[h - 26:h, x0:x0 + 17].copy()
        gi = g[..., :3].astype(int)
        moss = (gi[..., 1] > gi[..., 0] + 6) & (gi[..., 1] > gi[..., 2] + 6) & (g[..., 3] > 0)
        donor = a[h - 26:h, 22:39] if x0 == 0 else a[h - 26:h, w - 39:w - 22]
        side = np.repeat(a[h // 2:h // 2 + 1, x0:x0 + 17], 26, 0)
        ledge = (np.arange(26) >= 9)[:, None]
        for m, src_ in ((moss & ledge, donor), (moss & ~ledge, side)):
            g[m] = src_[m]
        a[h - 26:h, x0:x0 + 17] = g
    rng = random.Random(8)
    WHITE, SOFT = (222, 226, 218), (136, 160, 160)
    GREEN, DGREEN = (142, 190, 126), (66, 112, 92)
    PINK, ROSE, GOLD = (240, 176, 180), (186, 104, 120), (236, 204, 118)

    def px(x, y, col, p=1.0):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < w and 0 <= y < h and ins[y, x] and rng.random() < p:
            a[y, x, :3] = col

    def stroke(pts, col, p=0.94, fat=False):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = int(max(abs(xb - xa), abs(yb - ya)) * 1.0) + 1
            for k in range(n + 1):
                x, y = xa + (xb - xa) * k / n, ya + (yb - ya) * k / n
                px(x, y, col, p)
                if fat:
                    px(x, y + 1, SOFT, 0.8)

    def leaf(x, y, ang, ln, wd, bend=0.18):
        """A tea leaf in chalk: rubbed-in green, lit half and dark half, midrib and veins, a clean outline."""
        ca, sa = math.cos(ang), math.sin(ang)
        R_ = int(ln + wd) + 2
        prof = lambda t: wd * math.sin(math.pi * min(1, max(0, t)) ** 0.82) ** 0.85 if 0 < t < 1 else 0
        inside = {}
        for dy in range(-R_, R_ + 1):
            for dx in range(-R_, R_ + 1):
                t = (dx * ca + dy * sa) / ln
                s = -dx * sa + dy * ca - bend * ln * math.sin(math.pi * np.clip(t, 0, 1)) * 0.5
                if 0 <= t <= 1 and abs(s) <= prof(t):
                    inside[(dx, dy)] = (t, s)
        for (dx, dy), (t, s) in inside.items():
            X, Y = int(round(x)) + dx, int(round(y)) + dy
            rim = any((dx + q, dy + r) not in inside for q, r in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if rim:
                px(X, Y, WHITE if s < 0 else GREEN, 0.97)
            elif abs(s) < 0.55:
                px(X, Y, WHITE, 0.95)
            elif abs((t * ln - abs(s) * 0.9) % 5) < 0.95:
                px(X, Y, SOFT if s < 0 else GREEN)
            else:
                px(X, Y, GREEN if s < 0 and (dx + dy) % 2 == 0 else DGREEN)

    def petal(x, y, ang, ln, wd, col, deep):
        """One petal from the heart out: rubbed chalk, darker toward the heart, a notched bright lip."""
        ca, sa = math.cos(ang), math.sin(ang)
        R_ = int(ln + 3)
        ins_ = {}
        for dy in range(-R_, R_ + 1):
            for dx in range(-R_, R_ + 1):
                t, s_ = (dx * ca + dy * sa) / ln, (-dx * sa + dy * ca) / wd
                lim = math.sin(math.pi * min(1, max(0, t)) ** 1.55) ** 0.62 if 0 < t < 1 else 0
                if 0 < t < 1 - 0.13 * math.exp(-(s_ / 0.22) ** 2) and abs(s_) <= lim:
                    ins_[(dx, dy)] = (t, s_)
        for (dx, dy), (t, s_) in ins_.items():
            X, Y = int(round(x)) + dx, int(round(y)) + dy
            rim = any((dx + q, dy + r) not in ins_ for q, r in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if rim:
                px(X, Y, WHITE if t > 0.45 and s_ * (ca - sa) < 0.55 else deep)
            else:
                v_ = t * 1.5 + BAYER[Y % 4, X % 4] * 0.5 - 0.35 * (abs(s_) < 0.12) - 0.3 * max(0, s_)
                px(X, Y, (250, 214, 210) if v_ > 1.18 else col if v_ > 0.66 else deep if v_ > 0.28 else (112, 52, 74))

    def bloom(x, y, r, turn=0.0, squash=1.0):
        """A wild tea camellia: back petals, front petals over them, a burst of gold stamens."""
        for ring, (n, ln) in enumerate(((5, 1.0), (4, 0.74))):
            for k in range(n):
                petal(x, y, turn + ring * 0.62 + k * 2 * math.pi / n, r * ln, r * ln * 0.50, PINK, ROSE)
        for k in range(15):
            an, rr = turn + k * 2 * math.pi / 15, r * (0.20 + 0.13 * (k % 2))
            X, Y = x + math.cos(an) * rr, y + math.sin(an) * rr
            stroke([(x, y), (X, Y)], (168, 120, 62), 1)
            px(X, Y, (252, 236, 168))
        px(x, y, GREEN)

    def bud(x, y, ang, r):
        petal(x, y, ang - 0.28, r, r * 0.42, PINK, ROSE)
        petal(x, y, ang + 0.22, r * 0.95, r * 0.40, PINK, ROSE)
        leaf(x, y, ang - 0.75, r * 0.62, r * 0.2, 0.1)
        leaf(x, y, ang + 0.75, r * 0.62, r * 0.2, -0.1)

    W_, H_ = X1 - X0, Y1 - Y0
    P = lambda u, v: (X0 + u * W_, Y0 + v * H_)
    # one long branch of the tea bush across the whole slate
    br = [P(0.03, 0.90), P(0.13, 0.72), P(0.26, 0.70), P(0.40, 0.56), P(0.54, 0.60), P(0.68, 0.45), P(0.80, 0.44), P(0.91, 0.28)]
    fine = []
    for k in range(len(br) - 1):
        p0, p1, p2, p3 = br[max(0, k - 1)], br[k], br[k + 1], br[min(len(br) - 1, k + 2)]
        for q in range(12):
            t = q / 12
            fine.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                     + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    fine.append(br[-1])
    at = lambda u: fine[int(u * (len(fine) - 1))]
    for u, ang, ln, wd in ((0.10, -2.0, 24, 6.0), (0.16, 0.55, 27, 6.5), (0.27, -1.15, 33, 8.0), (0.36, 0.80, 30, 7.0),
                           (0.45, -1.95, 31, 7.5), (0.56, 0.95, 31, 7.5), (0.60, -1.1, 34, 8.0), (0.72, 0.55, 33, 7.5),
                           (0.78, -1.9, 27, 6.5), (0.90, 0.35, 24, 5.5), (0.93, -1.5, 22, 5.0), (1.0, -0.55, 21, 4.2)):
        x, y = at(u)
        leaf(x, y, ang, ln, wd, 0.16 if ang > 0 else -0.16)
    stroke(fine, WHITE, 0.97)
    stroke([(x, y + 1) for x, y in fine[:60]], SOFT, 0.95)
    stroke([(x, y + 2) for x, y in fine[:26]], SOFT, 0.8)
    for u, tu, tv, ang in ((0.24, 0.20, 0.34, -1.9), (0.52, 0.53, 0.24, -1.3), (0.80, 0.84, 0.74, 0.9)):
        x, y = at(u)                                       # side twigs, each ending in a bud
        ex, ey = P(tu, tv)
        mx, my = (x + ex) / 2 + 3, (y + ey) / 2
        stroke([(x, y), (mx, my), (ex, ey)], WHITE)
        leaf(mx, my, ang + 0.9, 17, 4.2)
        bud(ex, ey, ang, 13)
    for u, dx, dy, r, tn in ((0.37, 0, -4, 20, 0.35), (0.675, 1, -3, 21, 1.0)):
        x, y = at(u)
        bloom(x + dx, y + dy, r, tn)
    save(a, rel)


def cork():
    """The cork was all speckle: most grains sink into the sheet, a few stay."""
    rel = 'props/room3/corkboard.png'
    a = original(rel)
    from scipy import ndimage
    h, w = a.shape[:2]
    med = np.stack([ndimage.median_filter(a[..., k], 7) for k in range(3)], -1)
    inner = np.zeros((h, w), bool)
    inner[12:h - 14, 12:w - 24] = True
    c = a[..., :3].astype(int)
    brown = (c[..., 0] >= c[..., 1]) & (c[..., 1] >= c[..., 2]) & (np.abs(c - med.astype(int)).sum(-1) < 190)
    lone = ndimage.uniform_filter((np.abs(c - med.astype(int)).sum(-1) > 20).astype(float), 9) < 0.45
    keep = np.random.default_rng(4).random((h // 2 + 1, w // 3 + 1)).repeat(2, 0).repeat(3, 1)[:h, :w] < 0.22
    m = inner & brown & lone & ~keep
    a[m, :3] = med[m]
    save(a, rel)


def records():
    """The cloths join their rooms' parts; the leaves and the board go back on the work table."""
    for room in (1, 2, 3):
        fp = os.path.join(R, 'parts', f'props_room{room}.json')
        raw = json.load(open(fp))
        ps = raw['props'] if isinstance(raw, dict) else raw
        ps[:] = [p for p in ps if not p['name'].startswith('cloth_')]
        for k, (n, rm, x0, x1, yb, yf, bl, br, hang, dark, what) in enumerate(CLOTHS):
            if rm != room:
                continue
            x, y, fr = cloth(x0, x1, yb, yf, bl, br, hang, dark, seed=3 + k)
            save(fr[0], f'props/room{rm}/{n}.png')
            save(np.concatenate(fr, 1), f'props/room{rm}/{n}_sheet.png')
            h, w = fr[0].shape[:2]
            ps.insert(0, dict(name=n, room=rm, layer='counter', x=x, y=y, w=w, h=h, draggable=False, placed_by_default=True,
                              under=True, file=f'props/room{rm}/{n}.png', frames=N, fps=10,
                              sheet=f'props/room{rm}/{n}_sheet.png', sheet_cols=N, desc=what))
        for p in ps:
            if p['name'] == 'cutting_board_leaves':
                p.update(placed_by_default=True, x=300, y=262)
            elif p['name'] == 'basket_fresh_leaves':
                p.update(placed_by_default=True, x=408, y=233)
        json.dump(raw, open(fp, 'w'), indent=1)


if __name__ == '__main__':
    mend_shell('layers/room/10_room_shell.png')
    clear_smoke()
    board()
    cork()
    records()
    # the files made from these: 3x copies, and the shell with its default wall and ceiling props baked in
    def x3(rel):
        im = Image.open(os.path.join(R, rel))
        dst = os.path.join(R, rel.replace('props/', 'props_3x/', 1))
        im.resize((im.width * 3, im.height * 3), 0).save(dst, optimize=True)
    for n in ('room1/furnace_fire', 'room1/recipe_board', 'room3/corkboard') + tuple(f'room{c[1]}/{c[0]}' for c in CLOTHS):
        for suf in ('.png', '_sheet.png'):
            if os.path.exists(os.path.join(R, 'props', n + suf)) and (
                    n.split('/')[1].startswith('cloth') or os.path.exists(os.path.join(R, 'props_3x', n + suf))):
                x3(f'props/{n}{suf}')
    sc = json.load(open(os.path.join(R, 'scene.json')))
    baked = next(l for l in sc['layers'] if l['name'] == '11_room_shell_furnished')
    out = Image.open(os.path.join(R, 'layers/room/10_room_shell.png')).convert('RGBA')
    ps = [p for p in sc['props'] if p['name'] in baked['baked']]
    for layer in ('wall', 'ceiling'):
        for p in ps:
            if p['layer'] == layer:
                im = Image.open(os.path.join(R, p['file'])).convert('RGBA')
                tmp = Image.new('RGBA', out.size)
                tmp.paste(im, (p['x'], p['y']))
                out.alpha_composite(tmp)
    out.save(os.path.join(R, baked['file']), optimize=True)
