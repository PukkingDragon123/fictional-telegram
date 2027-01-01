"""The view through the back window, framed for the brewer's camera.

Behind the window glass, far to near:
  sky, clouds and the far range (remake/layers/outside, a slice where the skyline sits low so
  the upper panes show sky and peaks), the far shore a little under eye level (the teahouse
  stands on the hillside above the lake), the lake a calm band low in the panes with its
  reflections and the wooded islets, and only now and then a tiny glint on a ripple;
  a bird or two crossing the sky in bounding flight: flapping bursts climb against gravity, wings-
  folded glides sink, a soft pull back to their cruising height (integrated, not drifted);
  the grass and flowers of the bank just outside (the near strip of remake 07_flowers_close);
  a maple branch reaching in at the top left and a black-pine bough at the right, close outside
  the glass: chains of springs (the root kicked by the wind gusts, each outer segment and every
  leaf dragged along by its parent's acceleration), so they swing, overshoot and settle.
No lake life, no butterflies.
"""
import math
import os

import numpy as np
from PIL import Image

import physics_motion as PM

FPS, LOOP = 10, 96
T = LOOP / FPS
# the wind: (time s, strength)
GUSTS = [(0.7, 1.0), (2.9, 0.45), (4.4, 0.8), (6.8, 0.55), (8.3, 0.9)]


def pnoise(seed, t, rate, period=T):
    """periodic smooth value noise in [-1, 1] (knots wrap round the loop)"""
    M = max(1, int(round(period * rate)))
    u = (t % period) * M / period
    i = math.floor(u)
    f = u - i
    r = np.random.default_rng
    a = r(seed * 1000 + (i % M)).uniform(-1, 1)
    b = r(seed * 1000 + ((i + 1) % M)).uniform(-1, 1)
    return a + (b - a) * f * f * (3 - 2 * f)


def track():
    return PM.Track(LOOP, FPS, loop=True)


FAR_XY = (512, 104)          # panorama px at the window box's top-left (skyline low, shore at local 47)
GRASS_SRC = (600, 190)       # where the bank strip is cut from in 07_flowers_close
GRASS_AT = 55                # local row the bank strip starts at
SHORE = 47                   # local row of the far shore / water line

# the wind outside reaches the trees a moment before it pushes in at the doorway
WIND = [(t - 0.35, s) for (t, s) in GUSTS]

LEAF = [(20, 52, 34), (34, 82, 44), (58, 116, 50), (96, 152, 58), (150, 194, 82), (204, 228, 128)]
PINE = [(14, 34, 34), (22, 54, 44), (36, 80, 52), (62, 110, 60), (104, 146, 76)]
BARK = [(40, 28, 32), (66, 46, 44), (98, 72, 58)]
BIRD = [(44, 50, 74), (70, 80, 110)]


SKY_ROW0 = 103               # 00_sky row at the top of the glass (the sky just above the horizon)
CLOUD_XY = (355, 90)         # 01_clouds px at the top-left of the glass (a cumulus over the upper panes)

ROCK = [(56, 66, 106), (70, 84, 126), (92, 108, 150), (118, 138, 176), (146, 166, 198)]
SNOW = [(148, 162, 198), (196, 208, 230), (236, 240, 246)]
MIST = (164, 186, 214)
HILL = [(30, 56, 70), (40, 74, 84), (56, 96, 98), (80, 122, 112)]


def _smooth_noise(rng, n, step):
    k = np.arange(0, n + step, step)
    v = rng.uniform(-1, 1, len(k))
    return np.interp(np.arange(n), k, v)


def _ranges(w, h, rng):
    """the far range (snow on the peaks, lit flanks to the left), a nearer wooded ridge along the far
    shore, and the calm water mirroring both. Local rows: shore at SHORE."""
    img = np.zeros((h, w, 4), np.uint8)
    xs = np.arange(w)
    peaks = [(-6, 17, 24, 22), (22, 24, 26, 20), (60, 15, 18, 22), (98, 27, 30, 26), (138, 19, 22, 26), (176, 22, 24, 20)]
    top = np.full(w, float(SHORE))
    owner = np.zeros(w, int)
    jag = _smooth_noise(rng, w, 3) * 0.9 + _smooth_noise(rng, w, 7) * 1.2
    for k, (px, ph, hl, hr) in enumerate(peaks):
        d = xs - px
        hw = np.where(d < 0, hl, hr)
        prof = ph * np.clip(1 - np.abs(d) / hw, 0, 1) ** 1.35
        y = SHORE - 2 - prof + jag * (prof > 2)
        better = y < top
        top = np.where(better, y, top)
        owner = np.where(better, k, owner)
    for x in range(w):
        px, ph, hl, hr = peaks[owner[x]]
        y0 = int(math.ceil(top[x]))
        for y in range(max(0, y0), SHORE):
            depth = (y - top[x]) / max(1.0, SHORE - top[x])
            spine = px + (y - (SHORE - 2 - ph)) * 0.18 * math.sin(owner[x] * 2.1 + y * 0.35)
            lit = x < spine
            gully = (math.sin(x * 1.3 + y * 0.45 + owner[x]) > 0.75) and depth > 0.2
            ri = 3 if lit else 1
            ri -= 1 if gully else 0
            ri += 1 if (lit and y - top[x] < 1.5) else 0
            c = np.array(ROCK[int(np.clip(ri, 0, 4))], float)
            snowline = SHORE - 2 - ph * 0.5 + 2.2 * math.sin(x * 0.9 + owner[x] * 3)
            if y < snowline and ph > 16:
                si = 2 if lit else 1
                if gully:
                    si -= 1
                c = np.array(SNOW[max(0, si)], float)
            # haze thickens toward the foot of the range
            hz = np.clip((depth - 0.35) / 0.65, 0, 1) * 0.75
            c = c * (1 - hz) + np.array(MIST) * hz
            img[y, x, :3] = c.astype(np.uint8)
            img[y, x, 3] = 255
    # the wooded ridge along the far shore: rounded tree crowns, lit tops
    hill = SHORE - 3.2 - (np.abs(_smooth_noise(rng, w, 9)) * 3.0 + _smooth_noise(rng, w, 2) * 0.8)
    for x in range(w):
        for y in range(int(math.ceil(hill[x])), SHORE + 1):
            k = 2 if y - hill[x] < 1 else 1 if y < SHORE - 1 else 0
            if k == 2 and (x * 7 + y) % 5 == 0:
                k = 3
            img[y, x] = (*HILL[k], 255)
    # the water: sky-pale at the far edge deepening toward you, the shore and peaks mirrored in it,
    # broken a little by long low ripples
    for y in range(SHORE + 1, h):
        t = (y - SHORE) / max(1, h - SHORE)
        base = np.array([132, 170, 206]) * (1 - t) + np.array([58, 104, 152]) * t
        sy = 2 * SHORE - y + 1
        shift = int(round(0.9 * math.sin(y * 2.3) + 0.6 * math.sin(y * 0.7 + 1)))
        streak = (y - SHORE) % 4 == 2
        for x in range(w):
            sx = min(w - 1, max(0, x + shift))
            if 0 <= sy < h and img[sy, sx, 3] > 0 and not streak:
                c = img[sy, sx, :3].astype(float) * 0.62 + base * 0.38
                c *= 0.86
            else:
                c = base + (14 if streak and (x + y * 3) % 9 < 5 else 0)
            img[y, x, :3] = np.clip(c, 0, 255).astype(np.uint8)
            img[y, x, 3] = 255
    # the far shore line: a thin pale beach and its dark edge
    for x in range(w):
        img[SHORE + 1, x, :3] = (168, 176, 160) if (x // 3) % 4 else (128, 146, 140)
    return img


def _far(root, w, h, rng):
    od = os.path.join(root, 'remake', 'layers', 'outside')
    sky = np.array(Image.open(os.path.join(od, '00_sky.png')).convert('RGBA'))
    far = sky[SKY_ROW0:SKY_ROW0 + h, 512:512 + w].copy()
    cl = np.array(Image.open(os.path.join(od, '01_clouds.png')).convert('RGBA'))
    cx, cy = CLOUD_XY
    c = np.zeros((h, w, 4), np.uint8)
    c_src = cl[cy:cy + h, cx:cx + w]
    c[:c_src.shape[0]] = c_src
    m = c[..., 3] > 0
    far[m] = c[m]
    rng_img = _ranges(w, h, rng)
    m = rng_img[..., 3] > 0
    far[m] = rng_img[m]
    g = np.array(Image.open(os.path.join(od, '07_flowers_close.png')).convert('RGBA'))
    gx, gy = GRASS_SRC
    strip = g[gy:gy + (h - GRASS_AT), gx:gx + w]
    return far, strip


def _over(dst, src, x, y):
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    m = s[..., 3] > 0
    d = dst[y0:y1, x0:x1]
    d[m] = s[m]


# ---------------------------------------------------------------- birds
def _bird_paths(tr, w):
    """bounding flight: a flapping burst gives lift greater than gravity, a glide gives less; drag on
    the vertical, and a soft spring back to the cruising height keeps it from wandering off."""
    birds = []
    for (t0, dur, y_c, d, span, flap_hz, burst, glide, seed) in (
            (0.9, 5.4, 9.0, 1, 3, 7.0, 0.55, 0.45, 1),
            (5.6, 6.6, 20.0, -1, 2, 8.5, 0.45, 0.6, 2)):
        n = int(dur * PM.SUB)
        y, vy = y_c, 0.0
        g = 70.0
        Y = np.zeros(n)
        F = np.zeros(n, bool)
        ph = 0.0
        for s in range(n):
            t = s / PM.SUB
            cyc = (t + 0.13 * seed) % (burst + glide)
            flapping = cyc < burst
            lift = g * (1.55 if flapping else 0.55)
            a = g - lift - 2.2 * vy - 6.0 * (y - y_c)
            vy += a / PM.SUB
            y += vy / PM.SUB
            Y[s], F[s] = y, flapping
        x_from, x_to = (-8, w + 8) if d > 0 else (w + 8, -8)
        birds.append(dict(t0=t0, dur=dur, Y=Y, F=F, x_from=x_from, x_to=x_to, span=span, flap_hz=flap_hz))
    return birds


def _draw_bird(img, x, y, span, pose, col):
    """pose: -1 wings up, 0 level, 1 wings down"""
    xi, yi = int(round(x)), int(round(y))
    pts = [(0, 0)] + ([(0, 1)] if span > 2 else [])
    for i in range(1, span + 1):
        if pose < 0:
            dy = -int(math.ceil(i * 0.7))
        elif pose > 0:
            dy = 1 if i == span else 0
        else:
            dy = -1 if i == span else 0
        pts += [(i, dy), (-i, dy)]
    H, W = img.shape[:2]
    for (dx, dy) in pts:
        px, py = xi + dx, yi + dy
        if 0 <= px < W and 0 <= py < H:
            img[py, px] = (*col, 255)


# ---------------------------------------------------------------- branches
def _chain(tr, freqs, zetas, gains, kick, air_seed):
    """root angle (spring kicked by the wind), each outer segment a follow spring on its parent"""
    kicks = [(t, kick * s) for (t, s) in WIND]
    air = lambda t: 0.25 * pnoise(air_seed, t, 0.8)
    th = [PM.spring(tr, 0.0, freq=freqs[0], zeta=zetas[0], kicks=kicks, force=air)]
    acc = tr.accel(th[0])
    for k in range(1, len(freqs)):
        th.append(PM.follow(tr, acc, freq=freqs[k], zeta=zetas[k], gain=gains[k]))
        acc = tr.accel(th[-1])
    flutter = [PM.follow(tr, acc, freq=f, zeta=0.18, gain=0.06) for f in (3.4, 4.1, 4.9)]
    return [tr.frames(a) for a in th], [tr.frames(a) for a in flutter]


def _branch_geo(root, segs, rng, kind):
    """skeleton (segment lengths and rest angles from straight down, + toward +x) and the leaf / tuft
    positions along it as (segment index, fraction, side offset angle, size)"""
    leaves = []
    for si, (ln, a) in enumerate(segs):
        nk = 4 if kind == 'maple' else 3
        for k in range(nk):
            f = (k + 0.6) / nk
            for side in (-1, 1):
                if rng.random() < 0.85:
                    leaves.append((si, f, side * rng.uniform(0.6, 1.3), rng.uniform(4, 8) if kind == 'maple' else
                                   rng.uniform(5, 7.5), rng.uniform(2.4, 3.4)))
    leaves.append((len(segs) - 1, 1.0, 0.0, 3.0, 2.8))
    return dict(root=root, segs=segs, leaves=leaves, kind=kind)


def _pose(geo, angs):
    """joint positions for the given per-segment extra angles"""
    x, y = geo['root']
    cum = 0.0
    pts = [(x, y)]
    dirs = []
    for (ln, a0), da in zip(geo['segs'], angs):
        cum += da                                   # a root swing carries everything beyond it
        a = a0 + cum
        x, y = x + math.sin(a) * ln, y + math.cos(a) * ln
        pts.append((x, y))
        dirs.append(a)
    return pts, dirs


def _line(img, p0, p1, col, wdt=1):
    n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) * 2) + 1
    H, W = img.shape[:2]
    for k in range(n + 1):
        t = k / n
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        for o in range(wdt):
            px, py = int(math.floor(x)) + (o if wdt > 1 else 0), int(math.floor(y))
            if 0 <= px < W and 0 <= py < H:
                img[py, px] = (*col, 255)


def _maple_leaf(img, cx, cy, R, rot, lit):
    H, W = img.shape[:2]
    for py in range(int(cy - R - 1), int(cy + R + 2)):
        for px in range(int(cx - R - 1), int(cx + R + 2)):
            if not (0 <= px < W and 0 <= py < H):
                continue
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            r = math.hypot(dx, dy)
            th = math.atan2(dy, dx) - rot
            rr = R * (0.58 + 0.42 * abs(math.cos(2.5 * th)))
            if r > rr:
                continue
            # sun from the upper left: the upper-left half lit, a pale vein, the lower right in shade
            sh = -(dx * 0.7 + dy * 0.7) / max(R, 1e-3)
            k = int(np.clip(round(2.4 + lit + sh * 1.4), 0, 5))
            img[py, px] = (*LEAF[k], 255)


def _pine_tuft(img, cx, cy, L, rot, lit):
    H, W = img.shape[:2]
    for j in range(11):
        a = rot + (j - 5) * 0.28
        for s in np.arange(0.5, L, 0.5):
            x, y = cx + math.sin(a) * s, cy - math.cos(a) * s * 0.85
            px, py = int(math.floor(x)), int(math.floor(y))
            if 0 <= px < W and 0 <= py < H:
                up = -math.cos(a) > 0.2
                k = 3 if (s > L * 0.6 and up) else 2 if up else 1
                img[py, px] = (*PINE[min(4, k + lit)], 255)
    px, py = int(cx), int(cy)
    if 0 <= px < W and 0 <= py < H:
        img[py, px] = (*PINE[0], 255)


# ---------------------------------------------------------------- the view
def window_view(root, box, mask, n=LOOP, seed=7):
    """box: (x, y, w, h) of the glass on screen; mask: its (h, w) glass pixels.
    Returns n RGBA frames (h, w)."""
    rng = np.random.default_rng(seed)
    w, h = box[2], box[3]
    far, strip = _far(root, w, h, rng)
    tr = track()
    birds = _bird_paths(tr, w)
    # glints: now and then one ripple catches the sun on the far water
    water = np.zeros((h, w), bool)
    water[SHORE + 3:GRASS_AT + 12] = True
    fb = far[..., :3].astype(int)
    water &= (fb[..., 2] > fb[..., 0] + 25)
    wy, wx = np.nonzero(water)
    glints = []
    t = 0.7
    while t < T - 0.3:
        k = rng.integers(0, len(wy))
        glints.append((t, rng.uniform(0.35, 0.6), int(wx[k]), int(wy[k])))
        t += rng.uniform(1.6, 2.8)
    maple = _branch_geo((-8.0, -12.0), [(19, 0.85), (16, 0.5), (13, 0.18)], rng, 'maple')
    m_ang, m_fl = _chain(tr, (0.75, 1.6, 2.4), (0.10, 0.14, 0.16), (1.0, 0.55, 0.45), 0.55, 301)
    pine = _branch_geo((w + 8.0, -8.0), [(20, -1.05), (16, -0.7), (10, -0.35)], rng, 'pine')
    p_ang, p_fl = _chain(tr, (0.6, 1.3, 2.0), (0.12, 0.16, 0.18), (1.0, 0.5, 0.4), 0.35, 302)
    frames = []
    for f in range(n):
        t = f / FPS
        img = far.copy()
        for (t0, life, gx, gy) in glints:
            age = (t - t0) % T
            if age < life:
                hot = age < life * 0.45
                img[gy, gx, :3] = (236, 244, 250) if hot else (180, 206, 226)
                if hot and age > life * 0.15:
                    for (dx, dy) in ((-1, 0), (1, 0)):
                        if 0 <= gx + dx < w:
                            img[gy, gx + dx, :3] = (170, 198, 222)
        for b in birds:
            age = (t - b['t0']) % T
            if age >= b['dur']:
                continue
            s = min(len(b['Y']) - 1, int(age * PM.SUB))
            x = b['x_from'] + (b['x_to'] - b['x_from']) * age / b['dur']
            if b['F'][s]:
                ph = (age * b['flap_hz']) % 1
                pose = -1 if ph < 0.4 else (1 if ph > 0.7 else 0)
            else:
                pose = 0
            _draw_bird(img, x, b['Y'][s], b['span'], pose, BIRD[0] if b['span'] > 2 else BIRD[1])
        _over(img, strip, 0, GRASS_AT)
        # the branches outside the glass
        for geo, angs, fl in ((pine, p_ang, p_fl), (maple, m_ang, m_fl)):
            pts, dirs = _pose(geo, [a[f] for a in angs])
            for k in range(len(pts) - 1):
                _line(img, pts[k], pts[k + 1], BARK[1], 2 if k == 0 else 1)
            for li, (si, fr_, side, ln, R) in enumerate(geo['leaves']):
                p0, p1 = pts[si], pts[si + 1]
                bx, by = p0[0] + (p1[0] - p0[0]) * fr_, p0[1] + (p1[1] - p0[1]) * fr_
                fla = fl[li % 3][f]
                a = dirs[si] + side + fla * (1 + li % 2)
                if geo['kind'] == 'maple':
                    tx, ty = bx + math.sin(a) * ln * 0.7, by + math.cos(a) * ln * 0.7
                    _line(img, (bx, by), (tx, ty), BARK[2])
                    _maple_leaf(img, tx, ty, R, a + 0.6 * li, 1 if li % 3 == 0 else 0)
                else:
                    tx, ty = bx + math.sin(a) * 2.0, by + math.cos(a) * 2.0
                    _pine_tuft(img, tx, ty, ln, -a * 0.4 + (li % 3 - 1) * 0.3, 1 if li % 2 else 0)
        img[~mask] = 0
        frames.append(img)
    return frames
