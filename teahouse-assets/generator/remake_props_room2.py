"""Remake of the room-2 (seating and window) props, at the pack's own pixel size.

Same things, same places and sizes as the pack, drawn again with bolder shapes, real volume and more
hand-placed detail: menu tags, the pendulum clock, the paper lanterns, the glass wind chime, the plants on
the sill, the curtain pole, and the customer side of the counter (cups, pots, bell, dango, card).
The drapes are in remake_props_room2_cloth.py, Uncle Pong in remake_props_room2_pong.py."""
import math
import random
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new, fill, paste
from pixel import PAL, RAMPS, RUNES

F8 = 8


# ---------------------------------------------------------------- small shared bits
def rune(a, x, y, ch, c, carved=None, bleed=None):
    """One 3x5 rune. carved: colour for the lit lower-right lip of a carved groove; bleed: a softer ink
    pixel where the brush started each stroke."""
    g = RUNES.get(ch.upper())
    if g is None:
        return
    pts = [(gx, gy) for gy, row in enumerate(g) for gx, v in enumerate(row) if v == '#']
    s = set(pts)
    for (gx, gy) in pts:
        put(a, x + gx, y + gy, c)
    if carved:
        for (gx, gy) in pts:
            for (dx, dy) in ((1, 0), (0, 1)):
                if (gx + dx, gy + dy) not in s and K.get(a, x + gx + dx, y + gy + dy)[3]:
                    put(a, x + gx + dx, y + gy + dy, carved)
    if bleed:
        for (gx, gy) in pts:
            if (gx, gy - 1) not in s and (gx - 1, gy) not in s:
                put(a, x + gx, y + gy, bleed)


def runes_v(a, x, y, word, c, gap=7, **kw):
    for k, ch in enumerate(word):
        rune(a, x, y + k * gap, ch, c, **kw)


def runes_h(a, x, y, word, c, **kw):
    for k, ch in enumerate(word):
        rune(a, x + k * 4, y, ch, c, **kw)


def cord(a, pts, c1='paper2', c2='paper0', c3=None):
    """Twisted hemp cord along a polyline: alternating light and dark pixels read as a twist."""
    k = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(n + (1 if (x1, y1) == pts[-1] else 0)):
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            put(a, x, y, c1 if (k // 2) % 2 == 0 else (c3 or c2))
            k += 1


def shear(sub, k, pivot=0):
    """Shear rows of an RGBA tile: x += round((y - pivot) * k). Returns a wider tile and its x offset."""
    h, w = sub.shape[:2]
    offs = [int(round((y - pivot) * k)) for y in range(h)]
    lo, hi = min(offs), max(offs)
    out = new(w + hi - lo, h)
    for y in range(h):
        out[y, offs[y] - lo:offs[y] - lo + w] = sub[y]
    return out, lo


def lacquer_seal(a, x, y, w, h, word, rng, ramp='red', chip=True):
    """A little lacquered price seal: bevel, glossy face, a rune, a chip showing wood."""
    r = RAMPS[ramp]
    m = K.rect(a.shape[1], a.shape[0], x, y, w, h)
    m[y, x] = m[y, x + w - 1] = m[y + h - 1, x] = m[y + h - 1, x + w - 1] = False
    fill(a, m, f'{ramp}3')
    for i in range(x + 1, x + w - 1):
        put(a, i, y, f'{ramp}4')
        put(a, i, y + h - 1, f'{ramp}1')
    for j in range(y + 1, y + h - 1):
        put(a, x, j, f'{ramp}4')
        put(a, x + w - 1, j, f'{ramp}1')
    put(a, x + 1, y + 1, f'{ramp}5')
    put(a, x + 2, y + 1, f'{ramp}4')
    runes_h(a, x + (w - 3) // 2, y + (h - 5) // 2, word, 'paper4')
    if chip:
        put(a, x + w - 2, y + h - 2, 'wood2'); put(a, x + w - 1, y + h - 2, 'wood1'); put(a, x + w - 2, y + h - 1, 'wood1')


# ---------------------------------------------------------------- menu tags
@rprop('menu_tags', anchor='tl')
def menu_tags():
    """A batten nailed to the wall with cup hooks; three wooden tags hang from hemp cords (the third hook
    is empty, a snapped cord end still on it), carved and inked runes, red lacquer price seals; the last
    tag hangs crooked. A torn SOLD OUT strip is pinned in the gap."""
    rng = random.Random(2001)
    W, H = 84, 115
    a = new(W, H)
    # the batten: squared timber, lit top arris, two forged nails, a chip
    K.board(a, 1, 2, 82, 7, 'h', base=3, seed=3.1, bevel=1, chips=2, rng=rng)
    for x in range(1, 83):
        put(a, x, 1, 'wood5' if x % 9 else 'wood4')                 # the top face, seen just from below
    K.nail(a, 3, 4); K.nail(a, 79, 4)
    for x in (24, 25, 56):                                          # dust and an old split
        put(a, x, 1, 'paper2')
    for x in range(40, 50):
        put(a, x, 6, 'wood1')
    put(a, 50, 5, 'wood1')
    names = ['MATCHA', 'SENCHA', '', 'HOJI']
    prices = ['3', '4', '', '5']
    hs = [96, 86, 0, 101]
    bases = [4, 3, 0, 4]
    for i in range(4):
        x = 4 + i * 17
        hx = x + 7
        # cup hook under the batten
        put(a, hx, 9, 'stone2'); put(a, hx, 10, 'stone1'); put(a, hx + 1, 11, 'stone1'); put(a, hx, 11, 'stone3')
        if i == 2:                                                  # the missing tag: a snapped, frayed cord
            cord(a, [(hx, 12), (hx, 16)], 'paper2', 'paper0')
            put(a, hx - 1, 17, 'paper1'); put(a, hx + 1, 17, 'paper2'); put(a, hx, 18, 'paper1')
            continue
        hgt = hs[i]
        t = new(15, hgt)
        m = np.ones((hgt, 15), bool)
        for (cx, cy) in ((0, 0), (1, 0), (0, 1), (14, 0), (13, 0), (14, 1)):   # cut top corners
            m[cy, cx] = False
        m[hgt - 1, 0] = m[hgt - 1, 14] = False
        if i == 1:
            m[hgt - 1, 9:12] = False                               # a bite worn out of the foot
            m[hgt - 2, 10] = False
        K.board(t, 0, 0, 15, hgt, 'v', base=bases[i], seed=11.3 + i * 2.7, bevel=1, mask=m, ring=2.6, contrast=0.75)
        # the chamfers catch the light
        put(t, 2, 0, 'wood5'); put(t, 1, 1, 'wood5'); put(t, 0, 2, 'wood4')
        put(t, 12, 0, 'wood4'); put(t, 13, 1, 'wood2'); put(t, 14, 2, 'wood1')
        # drilled hole with the cord through it
        put(t, 7, 3, 'ink'); put(t, 8, 3, 'wood0'); put(t, 7, 4, 'wood0'); put(t, 8, 4, 'wood2')
        # carved and inked name, then the lacquered price
        runes_v(t, 6, 9, names[i], 'ink', carved=f'wood{min(6, bases[i] + 1)}')
        lacquer_seal(t, 3, hgt - 17, 9, 12, prices[i], rng)
        # handled, grubby foot, scratches, a water ring, a split up from the foot
        for yy in range(hgt - 4, hgt):
            for xx in range(15):
                if m[yy, xx] and (yy >= hgt - 2 or xx < 4 + (i % 2) * 6 or xx > 11):
                    K.tone(t, xx, yy, -1)
        for (sx, sy) in ((3, 30 + i * 5), (10, 52 - i * 3)):
            put(t, sx, sy, f'wood{min(6, bases[i] + 2)}'); put(t, sx + 1, sy + 1, f'wood{min(6, bases[i] + 2)}')
        if i == 0:
            for k in range(14):
                put(t, 11 - (k // 5), hgt - 18 - k, 'wood0')
            put(t, 12, hgt - 19, f'wood{bases[i] + 1}')
        if i == 3:
            for ang in range(0, 360, 20):
                xx = 8 + 3.2 * math.cos(math.radians(ang))
                yy = 52 + 2.6 * math.sin(math.radians(ang))
                if 200 < ang < 340:
                    continue
                K.tone(t, xx, yy, -1)
        if i == 3:                                                  # hangs crooked
            t, lo = shear(t, 0.075, 0)
            paste(a, t, x + lo, 12)
        else:
            paste(a, t, x, 12)
        cord(a, [(hx, 11), (hx - 1, 13), (hx, 15)], 'paper2', 'paper0', 'paper1')
        put(a, hx + 1, 13, 'paper1')
    # the torn SOLD OUT strip, pinned in the gap
    sw_, sh_ = 13, 27
    s = new(sw_, sh_)
    sm = np.ones((sh_, sw_), bool)
    top = [0, 1, 1, 0, 0, 1, 2, 1, 0, 0, 1, 1, 0]
    bot = [1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 0, 2, 3]
    for xx in range(sw_):
        sm[:top[xx], xx] = False
        sm[sh_ - bot[xx]:, xx] = False
    sm[:, 0] &= np.arange(sh_) % 7 != 3
    Y = np.arange(sh_)[:, None] * np.ones((1, sw_))
    v = 0.78 - 0.25 * (Y / sh_)
    K.paint_v(s, sm, v, ['paper1', 'paper2', 'paper3', 'paper4'], cuts=[0.25, 0.5, 0.62])
    for xx in range(sw_):                                           # fibres on the torn edges
        ys = np.nonzero(sm[:, xx])[0]
        if len(ys):
            put(s, xx, ys[0], 'paper4' if xx % 3 else 'white')
            put(s, xx, ys[-1], 'paper1')
    for yy in range(4, sh_ - 3):
        put(s, sw_ - 1, yy, 'paper2' if yy % 4 else 'paper1')
    for xx in range(1, sw_ - 1):                                    # a crease across
        put(s, xx, 15, 'paper2')
        put(s, xx, 14, 'paper4')
    runes_v(s, 5, 4, 'OUT', 'red2', bleed='red1')
    put(s, 10, sh_ - 5, None); put(s, 11, sh_ - 5, None); put(s, 11, sh_ - 6, None)    # curled corner
    put(s, 10, sh_ - 6, 'paper2'); put(s, 9, sh_ - 5, 'paper1')
    paste(a, s, 38, 37)
    put(a, 44, 38, 'jade4'); put(a, 45, 38, 'jade2'); put(a, 44, 39, 'jade2'); put(a, 45, 39, 'jade1')
    return [K.finish(a)]


# ---------------------------------------------------------------- pendulum clock
def _clock_base():
    rng = random.Random(2010)
    W, H = 58, 124
    a = new(W, H)
    # case body: a central board flanked by two turned half-columns
    K.board(a, 5, 12, 48, 104, 'v', base=2, seed=21.0, bevel=1, chips=3, rng=rng, ring=2.8)
    for cx in (7, 50):
        m = K.rect(W, H, cx - 3, 14, 7, 100)
        n = K.cyl_normals_v(W, H, cx + 0.5, 3.5)
        v = K.lambert(n, amb=0.1)
        Yg = np.arange(H)[:, None] * np.ones((1, W))
        rings = ((Yg - 14) % 24 < 2) | ((Yg - 14) % 24 == 12)      # turned rings on the columns
        v = v - 0.22 * rings
        K.paint_v(a, m, v, ['wood0', 'wood1', 'wood2', 'wood3', 'wood4', 'wood5'],
                  cuts=[0.18, 0.34, 0.5, 0.66, 0.86])
        for y in range(14, 114, 24):
            for xx in range(cx - 3, cx + 4):
                put(a, xx, y + 2, K.step(tuple(a[y + 2, xx, :3]), 1))
    # crown: cornice with dentils, a broken pediment, a brass finial
    K.board(a, 2, 9, 54, 5, 'h', base=3, seed=4.2, bevel=1)
    for x in range(3, 55, 3):
        put(a, x, 14, 'wood1'); put(a, x + 1, 14, 'wood3')         # dentil course
        put(a, x, 15, 'wood0'); put(a, x + 1, 15, 'wood1')
    ped = K.poly(W, H, [(3, 10), (29, 0), (55, 10)])
    ped &= ~K.poly(W, H, [(24, 10), (29, 5), (34, 10)])              # broken pediment: a notch for the finial
    K.wood(a, ped, 0, 0, 'h', 3, seed=8.0)
    for k in range(27):                                             # the raking mouldings
        put(a, 3 + k, 10 - k * 10 / 26, 'wood5'); put(a, 3 + k, 11 - k * 10 / 26, 'wood4')
        put(a, 55 - k, 10 - k * 10 / 26, 'wood2'); put(a, 55 - k, 11 - k * 10 / 26, 'wood1')
    fm = K.ell(W, H, 29, 6.5, 2.6, 3.2) | K.rect(W, H, 28, 8, 3, 3)
    K.dome(a, fm, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=2, spec_pow=20, spec_cols=['white'], spec_thr=0.9)
    put(a, 29, 2, 'gold2'); put(a, 29, 3, 'gold3')
    # dial: brass bezel, aged paper face with foxing, rune numerals, a crack in the glass
    cx, cy = 29, 35
    bez = K.ell(W, H, cx, cy, 18, 18) & ~K.ell(W, H, cx, cy, 14.6, 14.6)
    X, Y = K.grid(W, H)
    ang = np.arctan2(Y - cy, X - cx)
    nb = np.dstack([np.cos(ang) * 0.6, np.sin(ang) * 0.6, np.ones((H, W)) * 0.8])
    rr = np.hypot(X - cx, Y - cy)
    rad = np.clip((rr - 14.6) / 3.4, 0, 1)                           # a rounded bezel: inner half faces in
    nb[..., 0] *= (rad * 2 - 1)
    nb[..., 1] *= (rad * 2 - 1)
    nb /= np.linalg.norm(nb, axis=2, keepdims=True)
    K.paint_v(a, bez, K.lambert(nb, amb=0.12), ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'],
              spec=K.specular(nb, 26), spec_thr=0.85, spec_cols=['white'])
    face = K.ell(W, H, cx, cy, 14.6, 14.6)
    v = 0.9 - 0.25 * (rr / 14.6) ** 2 - 0.12 * ((X - cx + Y - cy) > 8)
    K.paint_v(a, face, v, ['paper1', 'paper2', 'paper3', 'paper4'], cuts=[0.45, 0.6, 0.72])
    for (fx, fy) in ((cx + 6, cy + 7), (cx - 8, cy + 4), (cx + 3, cy - 9)):       # foxing
        put(a, fx, fy, 'paper2'); put(a, fx + 1, fy, 'paper2'); put(a, fx, fy + 1, 'paper1')
    for k in range(60):
        an = math.radians(k * 6 - 90)
        r0 = 13.3
        if k % 5 == 0:
            for r in (13.2, 12.2, 11.4):
                put(a, cx + math.cos(an) * r, cy + math.sin(an) * r, 'ink')
        else:
            put(a, cx + math.cos(an) * r0, cy + math.sin(an) * r0, 'paper1')
    for k, ch in ((0, '1'), (3, '3'), (6, '6'), (9, '9')):
        an = math.radians(k * 30 - 90)
        rune(a, int(round(cx + math.cos(an) * 8.2 - 1)), int(round(cy + math.sin(an) * 8.2 - 2)), ch, 'wood0')
    put(a, cx - 1, cy, 'stone2')
    # waist moulding, then the glazed pendulum door
    K.board(a, 4, 55, 50, 4, 'h', base=4, seed=6.6, bevel=1)
    door = K.rect(W, H, 11, 60, 36, 46)
    K.board(a, 11, 60, 36, 46, 'v', base=3, seed=9.9, bevel=1)
    win = K.rect(W, H, 14, 63, 30, 40)
    K.wood(a, win, 0, 0, 'v', 1, seed=31.0, lo=0, hi=2)            # the dark back board inside
    for y in range(63, 103):
        put(a, 14, y, 'ink'); put(a, 15, y, 'wood0')
    for x in range(14, 44):
        put(a, x, 63, 'ink'); put(a, x, 64, 'wood0')
    # escutcheon and a little brass key in the door
    put(a, 44, 82, 'gold3'); put(a, 45, 82, 'gold2'); put(a, 44, 83, 'gold1'); put(a, 45, 83, 'ink'); put(a, 44, 84, 'gold1')
    # plinth and feet
    K.board(a, 3, 106, 52, 6, 'h', base=3, seed=2.5, bevel=1, chips=2, rng=rng)
    K.board(a, 6, 112, 46, 8, 'h', base=2, seed=1.9, bevel=1)
    for fx in (5, 46):
        fm = K.ell(W, H, fx + 3.5, 120, 4, 3) & (Y > 118)
        K.dome(a, fm, ['wood0', 'wood1', 'wood2', 'wood3'], R=2)
    # wear: a split in the left column, dust on the cornice, worm holes
    for k in range(9):
        put(a, 8 + (k // 4), 70 + k, 'wood0')
    for x in (8, 15, 16, 33, 41, 47):
        put(a, x, 9, 'paper2')
    for (wx, wy) in ((22, 26), (37, 47), (20, 110), (40, 116)):
        put(a, wx, wy, 'wood0')
    return a, (cx, cy)


@rprop('pendulum_clock', anchor='tl')
def pendulum_clock():
    """120 frames: 60 ticks of two frames each (the pendulum at the end of its swing, then passing the
    middle), so the red second hand goes once round and the loop is seamless."""
    base, (cx, cy) = _clock_base()
    W, H = base.shape[1], base.shape[0]
    bob = new(13, 13)
    K.dome(bob, K.ell(13, 13, 6.5, 6.5, 5.6, 5.6), ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=4,
           spec_pow=30, spec_thr=0.86, spec_cols=['white'])
    put(bob, 6, 6, 'gold1'); put(bob, 7, 7, 'gold1')                 # its engraved centre
    frames = []
    for f in range(120):
        tick, half = divmod(f, 2)
        a = base.copy()
        side = 1 if tick % 2 == 0 else -1
        ang = math.radians(9.5) * (side if half == 0 else side * 0.35)
        px0, py0 = 29.5, 66
        L = 27
        for t in range(L):
            x = px0 + math.sin(ang) * t
            y = py0 + math.cos(ang) * t
            put(a, x - 0.5, y, 'gold3'); put(a, x + 0.5, y, 'gold1')
        put(a, px0 - 1, py0 - 1, 'gold2'); put(a, px0, py0 - 1, 'gold2')
        bx, by = px0 + math.sin(ang) * (L + 3), py0 + math.cos(ang) * (L + 3)
        paste(a, bob, int(round(bx - 6.5)), int(round(by - 6.5)))
        # glass over the door window: a cobweb, two reflection streaks
        K.inner_lines(a, K.rect(W, H, 14, 63, 30, 40), n=0)
        for k in range(10):
            put(a, 37 + k // 2, 66 + k, 'haze1')
        for k in range(6):
            put(a, 40 + k // 2, 66 + k, 'haze2')
        for (wx, wy, r) in ((15, 64, 10),):
            for ang2 in (0.1, 0.5, 0.9, 1.3):
                for s_ in range(1, r):
                    put(a, wx + math.cos(ang2) * s_, wy + math.sin(ang2) * s_, 'stone2')
            for rr in (4, 7):
                for k in range(12):
                    an = 0.1 + 1.25 * k / 11
                    put(a, wx + math.cos(an) * (rr - 0.6 * math.sin(an * 2)), wy + math.sin(an) * (rr - 0.6 * math.sin(an * 2)), 'stone3')
        # hands: spade hour, long minute, the red seconds ticking round
        K.line(a, cx, cy, cx + 5, cy + 3, 'ink'); put(a, cx + 5, cy + 2, 'ink'); put(a, cx + 4, cy + 3, 'ink')
        K.line(a, cx, cy, cx + 3, cy - 10, 'ink')
        an = math.radians(tick * 6 - 90)
        K.line(a, cx - math.cos(an) * 3, cy - math.sin(an) * 3, cx + math.cos(an) * 12, cy + math.sin(an) * 12, 'red2')
        put(a, cx, cy, 'red3'); put(a, cx - 1, cy - 1, 'gold3')
        for (dx, dy, c) in ((-9, -8, 'white'), (-8, -9, 'white'), (-10, -6, 'cloud2'), (-7, -10, 'cloud2')):
            put(a, cx + dx, cy + dy, c)                               # glint on the dial glass
        for k in range(5):                                            # an old crack in that glass
            put(a, cx + 6 + k, cy - 10 + k + (k > 2), 'paper1')
        frames.append(K.finish(a))
    return frames


# ---------------------------------------------------------------- foliage helpers
def needle_pad(a, cx, cy, rx, ry, rng, ramp=('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')):
    """A cloud-pruned pine pad: a flat lumpy dome lit from the upper left, its underside in shade, needle
    tufts in fans over it, and spiky tufts breaking the outline."""
    H, W = a.shape[:2]
    m = K.ell(W, H, cx, cy, rx, ry)
    for k in range(5):                                                # lumps along the top edge
        t = (k + 0.5) / 5
        m |= K.ell(W, H, cx - rx + 2 * rx * t, cy - ry * 0.45, rx * 0.32, ry * 0.75)
    X, Y = K.grid(W, H)
    n = K.dome_normals(m, R=max(3, ry * 1.2), profile='round')
    v = K.lambert(n, amb=0.12)
    v = v - 0.35 * np.clip((Y - cy) / ry, 0, 1) ** 1.5                  # the underside
    # needle fans: short strokes radiating from little centres on a staggered grid
    fan = np.zeros((H, W))
    for j in range(-int(ry) - 2, int(ry) + 3, 3):
        for i in range(-int(rx) - 3, int(rx) + 4, 4):
            fx, fy = cx + i + (2 if (j // 3) % 2 else 0), cy + j
            for da in (-0.9, -0.3, 0.3, 0.9):
                for s_ in (1, 2):
                    x_, y_ = int(fx + math.sin(da) * s_), int(fy - math.cos(da) * s_ * 0.8)
                    if 0 <= x_ < W and 0 <= y_ < H:
                        fan[y_, x_] = 0.12 if s_ == 2 else -0.05
    v = v + fan * m
    K.paint_v(a, m, v, list(ramp), cuts=[0.25, 0.42, 0.58, 0.74, 0.9])
    # tufts on the rim
    edge = m & ~K.erode(m)
    ys, xs = np.nonzero(edge)
    for y, x in zip(ys, xs):
        if (x * 7 + y * 3) % 5 == 0 and y < cy + ry * 0.3:
            dx = -1 if x < cx else 1
            put(a, x + dx, y - 1, ramp[3] if y < cy else ramp[1])
    return m


def bark_limb(a, pts, r0, r1, ramp=('bark0', 'bark1', 'bark2', 'bark3', 'bark4', 'bark5'), fiss=True):
    H, W = a.shape[:2]
    m, samples = K.capsule(W, H, pts, r0, r1)
    n = K.dome_normals(m, R=max(1.5, r0), profile='round', blur=1)
    v = K.lambert(n, amb=0.1)
    if fiss:                                                          # bark fissures along the limb
        for i, (x, y, r) in enumerate(samples[::2]):
            if r < 1.6:
                continue
            for off in (-0.45, 0.35):
                put_v = (int(x + off * r), int(y + (i % 3) - 1))
                if 0 <= put_v[1] < H and 0 <= put_v[0] < W:
                    v[put_v[1], put_v[0]] -= 0.25
    K.paint_v(a, m, v, list(ramp), cuts=[0.22, 0.38, 0.55, 0.72, 0.9])
    return m


# ---------------------------------------------------------------- bonsai
@rprop('bonsai_pine', anchor='bc')
def bonsai_pine():
    """Twisted bonsai pine: a reddish trunk with fissured bark and a jin of dead silver wood, four
    cloud-pruned pads of needle fans, in a shallow indigo glazed tray pot with little feet, mossy soil."""
    rng = random.Random(2040)
    W, H = 66, 53
    a = new(W, H)
    bark_limb(a, [(31, 44), (27, 37), (33, 29), (29, 22), (30, 13)], 3.8, 1.4)
    bark_limb(a, [(28, 34), (19, 30), (10, 26)], 2.0, 0.8)
    bark_limb(a, [(32, 28), (42, 24), (53, 20)], 1.9, 0.8)
    bark_limb(a, [(30, 25), (37, 28), (41, 30)], 1.2, 0.7)
    for k in range(6):                                               # jin: a dead stub, bleached silver
        put(a, 34 + k, 36 - k // 2, 'stone4' if k % 2 else 'stone3')
        put(a, 34 + k, 37 - k // 2, 'stone2')
    put(a, 40, 33, 'stone2')
    NEED = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4')
    pads = [[(30, 11, 9, 4.2), (21, 12, 5.5, 3.2), (39, 12, 5.5, 3.2), (29, 7, 6, 3)],
            [(53, 18, 7.5, 3.6), (46, 19, 4.5, 2.8), (59, 19, 4.5, 2.8)],
            [(11, 22, 7.5, 3.6), (4, 23, 4.5, 2.8), (17, 23, 4, 2.8)],
            [(42, 28, 5, 2.8), (46, 29, 3.5, 2.2)]]
    for lobes in pads:
        K.foliage(a, lobes, NEED, rng, leaf_len=(2, 3), kind='needle', spacing=2.0, under=0.5, up_bias=1.2,
                  cuts=[0.3, 0.45, 0.6, 0.76])
    # pot: a shallow oval tray, glazed, with a rim and two feet
    X, Y = K.grid(W, H)
    body = K.rect(W, H, 13, 43, 40, 7)
    body &= ~((Y > 47) & ((X < 14.5) | (X > 51.5)))
    n = K.cyl_normals_v(W, H, 33, 21)
    v = K.lambert(n, amb=0.1) - 0.2 * np.clip((Y - 44) / 6, 0, 1)
    K.paint_v(a, body, v, ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4'], cuts=[0.2, 0.38, 0.58, 0.8])
    for x in range(13, 53):                                          # glaze runs and a lit rim lip
        put(a, x, 43, 'indigo4' if x < 40 else 'indigo3')
        if x % 6 == 2:
            put(a, x, 46, 'indigo1'); put(a, x, 47, 'indigo1')
    for fx in (16, 47):
        fill(a, K.rect(W, H, fx, 50, 4, 2), 'indigo1')
        put(a, fx, 50, 'indigo2')
    fill(a, K.ell(W, H, 33, 43, 19, 2), 'wood1')
    for x in range(16, 51):
        if (x * 5) % 7 < 3:
            put(a, x, 42, 'leaf2' if x % 3 else 'leaf3')               # moss
    put(a, 22, 42, 'stone3'); put(a, 23, 42, 'stone2'); put(a, 22, 43, 'stone1')     # a pebble
    put(a, 44, 44, 'indigo3'); put(a, 45, 44, 'paper2')              # a chip on the rim
    return [K.finish(a)]


# ---------------------------------------------------------------- succulent
@rprop('succulent_cup', anchor='bc')
def succulent_cup():
    """Echeveria rosette of fleshy spoon-shaped leaves with pink tips, seen a little from above, in a
    crackle-glazed celadon cup."""
    W, H = 20, 19
    a = new(W, H)
    cup, cm = K.lathe(16, 9, lambda t: 7.4 - 1.6 * t, ['jade0', 'jade1', 'jade2', 'jade3', 'jade4'],
                      spec_pow=30, spec_cols=['jade5'], spec_thr=0.9)
    for (x, y) in ((4, 3), (5, 4), (9, 5), (10, 4), (12, 6)):          # crackle in the glaze
        if cup[y, x, 3]:
            put(cup, x, y, 'jade1')
    paste(a, cup, 2, 10)
    for x in range(3, 17):
        put(a, x, 10, 'jade4' if x < 12 else 'jade3')
    cx, cy = 10, 9
    JR = ('jade1', 'jade2', 'jade3', 'jade4', 'jade5')
    order = []
    for (ln, wd, n, off, lift) in ((6.6, 2.3, 8, 0.0, 0.0), (4.6, 2.0, 6, 0.5, 0.1), (2.8, 1.5, 4, 0.2, 0.2)):
        for k in range(n):
            ang = 2 * math.pi * (k + off) / n
            ex, ey = math.cos(ang) * ln, math.sin(ang) * ln * 0.55 - lift * 4
            order.append((ey, ang, ln, wd, ex, ey))
    order.sort()
    for (_, ang, ln, wd, ex, ey) in order:
        m = leaf(a, cx + ex * 0.15, cy + ey * 0.15 + 1, math.atan2(ey, ex), math.hypot(ex, ey) * 0.95 + 1, wd, JR, vein=False)
        tx, ty = cx + ex * 1.05, cy + ey * 1.05 + 1
        put(a, tx, ty, 'pink3' if ty < cy + 1 else 'pink2')
    put(a, cx, cy - 1, 'jade5'); put(a, cx + 1, cy - 1, 'jade4'); put(a, cx, cy, 'jade3')
    return [K.finish(a)]


# ---------------------------------------------------------------- sake bottle vase
@rprop('sake_bottle_vase', anchor='bc')
def sake_bottle_vase():
    """An old iron-glazed tokkuri reused as a vase: a paper label with a brushed rune, a rope twist round
    the neck, a chipped lip; one white camellia with a gold boss and two glossy leaves."""
    W, H = 17, 41
    a = new(W, H)
    prof = lambda t: 1.6 + 0.2 * (t < 0.06) if t < 0.22 else 1.6 + 5.6 * math.sin(math.pi * min(1, (t - 0.18) / 0.95)) ** 0.8
    b, bm = K.lathe(15, 24, prof, ['stone0', 'stone1', 'stone2', 'stone3', 'stone4'], spec_pow=40,
                    spec_cols=['white'], spec_thr=0.86)
    for y in range(9, 24):                                              # tenmoku drips: rust streaks
        for x in (4, 9):
            if b[y, x, 3] and (y + x) % 5 < 3:
                put(b, x, y, 'copper1')
    paste(a, b, 1, 16)
    # label
    for y in range(25, 33):
        for x in range(5, 12):
            put(a, x, y, 'paper3' if x < 10 else 'paper2')
    for x in range(5, 12):
        put(a, x, 25, 'paper4'); put(a, x, 32, 'paper1')
    rune(a, 7, 27, 'S', 'ink')
    put(a, 11, 26, 'paper1')                                            # peeling corner
    # neck cord
    for x in range(6, 11):
        put(a, x, 20, 'paper2' if x % 2 else 'paper0')
    put(a, 10, 16, 'stone4'); put(a, 6, 16, 'stone1')
    # stem, leaves, flower
    for y in range(6, 17):
        put(a, 8, y, 'leaf1'); put(a, 9, y, 'leaf2' if y > 9 else 'leaf1')
    for (lx, ly, ang) in ((8, 12, -2.6), (9, 10, -0.4)):
        m, _ = K.capsule(W, H, [(lx, ly), (lx + math.cos(ang) * 3, ly + math.sin(ang) * 2.2), (lx + math.cos(ang) * 6, ly + math.sin(ang) * 3.5)], 1.6, 0.5, n=4)
        K.dome(a, m, ['leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4'], R=2, spec_pow=30, spec_cols=['leaf5'], spec_thr=0.9)
    fl = K.ell(W, H, 8.5, 5.5, 4.4, 3.8)
    K.dome(a, fl, ['paper2', 'paper3', 'paper4', 'white'], R=3)
    for (px_, py_) in ((6, 4), (10, 5), (8, 7), (7, 7)):               # petal edges
        put(a, px_, py_, 'paper2')
    put(a, 8, 5, 'gold3'); put(a, 9, 5, 'gold2'); put(a, 8, 4, 'gold4')
    return [K.finish(a)]


# ---------------------------------------------------------------- leaves + flowers helpers
def leaf(a, x, y, ang, L, Wd, ramp=('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'), vein=True, lift=0.0):
    """A pointed leaf from its stem (x, y) toward ang, lit as a gently folded blade with a midrib."""
    H, W = a.shape[:2]
    ca, sa = math.cos(ang), math.sin(ang)
    X, Y = K.grid(W, H)
    dx, dy = X - x, Y - y
    u = dx * ca + dy * sa
    w_ = -dx * sa + dy * ca
    t = np.clip(u / L, 0, 1)
    half = Wd * np.sin(np.pi * np.clip(0.1 + t * 0.95, 0, 1)) ** 1.1
    m = (u > -0.3) & (u < L + 0.3) & (np.abs(w_) <= half + 0.2)
    if not m.any():
        return m
    side = np.sign(w_)
    nx = -sa * side * 0.55 + ca * 0.15
    ny = ca * side * 0.55 + sa * 0.15
    n = np.dstack([nx, ny - lift, np.ones_like(nx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    v = K.lambert(n, amb=0.18)
    v = v + 0.12 * (1 - t) - 0.1 * t
    K.paint_v(a, m, v, list(ramp), cuts=[0.2, 0.36, 0.52, 0.68, 0.86][:len(ramp) - 1])
    if vein and L > 4:
        for s_ in range(1, int(L * 0.8)):
            put(a, x + ca * s_, y + sa * s_, ramp[1] if s_ > L * 0.3 else ramp[2])
    return m


def daisy(a, x, y, r=2.6, tilt=0.0, petal=('paper2', 'paper3', 'paper4', 'white'), eye=('gold1', 'gold2', 'gold3')):
    for k in range(9):
        an = k * 2 * math.pi / 9 + 0.2
        for s_ in range(1, int(r) + 2):
            px_, py_ = x + math.cos(an) * s_, y + math.sin(an) * s_ * (0.7 - tilt * 0.3)
            lit = math.cos(an + 2.3) > 0.2
            put(a, px_, py_, petal[3] if (lit and s_ < r) else (petal[2] if s_ < r else petal[1]))
    put(a, x, y, eye[2]); put(a, x + 1, y, eye[1]); put(a, x, y + 1, eye[1]); put(a, x + 1, y + 1, eye[0])


def clay_pot(w, h, ramp=('red0', 'red1', 'copper1', 'copper2', 'copper3', 'copper4'), seed=1, crack=True, moss=True):
    """Terracotta pot: a thick rolled rim, the body tapering to the foot, a crack, efflorescence, moss."""
    a = new(w, h)
    rim = 4
    body, bm = K.lathe(w, h - rim + 1, lambda t: (w / 2 - 1.5) * (1 - 0.2 * t), list(ramp[:5]), seed=seed)
    paste(a, body, 0, rim - 1)
    rm, _ = K.lathe(w, rim, lambda t: w / 2 - 0.2, list(ramp[1:]), seed=seed + 2, wobble=0)
    paste(a, rm, 0, 0)
    for x in range(1, w - 1):
        put(a, x, rim, ramp[0])                                          # shadow under the rim
        put(a, x, 0, ramp[5] if x < w * 0.6 else ramp[4])
    if crack:
        cx_ = int(w * 0.62)
        for yy in range(rim + 1, h - 2):
            put(a, cx_, yy, ramp[0])
            put(a, cx_ + 1, yy, ramp[3])
            if yy % 3 == 0:
                cx_ += 1 if (yy // 3) % 2 else -1
    for (ex, ey) in ((3, rim + 3), (4, rim + 4), (w - 6, h - 4), (w - 5, h - 3)):
        put(a, ex, ey, 'paper2')                                         # white bloom of salts
    if moss:
        for x in range(1, w - 1, 2):
            if (x * 7 + seed) % 5 < 2:
                put(a, x, rim, 'leaf2'); put(a, x, rim + 1, 'leaf1')
    return a


# ---------------------------------------------------------------- white flower pot
@rprop('white_flower_pot', anchor='tl')
def white_flower_pot():
    """A terracotta pot of white daisies: layered leaves lit from the window, flowers turned to the light,
    two buds, a dead leaf, the pot cracked and blooming with salts."""
    rng = random.Random(2060)
    W, H = 39, 46
    a = new(W, H)
    # leaves, back to front, darker at the back
    specs = []
    for k in range(26):
        ang = -math.pi / 2 + rng.uniform(-1.5, 1.5)
        L = rng.uniform(6, 10)
        bx, by = 19 + rng.uniform(-5, 5), 30 + rng.uniform(-2, 2)
        specs.append((by - math.sin(ang) * 3, bx, by, ang, L))
    specs.sort()
    G = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')
    for i, (_, bx, by, ang, L) in enumerate(specs):
        ex = bx + math.cos(ang) * L * 0.5
        ey = by + math.sin(ang) * L * 0.5
        rampk = G if i > 8 else G[:5]
        leaf(a, ex, ey, ang, L * 0.75, 2.1, rampk)
    # a yellowed dead leaf hanging over the rim
    leaf(a, 30, 30, 0.9, 6, 1.6, ('wood1', 'wood2', 'gold1', 'gold2'))
    # flowers on stems
    for (fx, fy, r) in ((12, 9, 3.0), (24, 6, 3.2), (31, 13, 2.6), (18, 16, 2.4), (7, 18, 2.2)):
        K.line(a, fx, fy + 1, 19, 28, 'leaf1')
        daisy(a, fx, fy, r)
    put(a, 27, 19, 'leaf4'); put(a, 27, 18, 'paper3')                  # buds
    put(a, 14, 22, 'leaf4'); put(a, 14, 21, 'paper4')
    pot = clay_pot(22, 16, seed=3)
    paste(a, pot, 8, 29)
    return [K.finish(a)]


# ---------------------------------------------------------------- curtain pole
@rprop('curtain_rod', anchor='tl')
def curtain_rod():
    """A bamboo pole on two wooden brackets: culm shaded as a cylinder, nodes every so often with their
    ridges, splits, a lashing of cord at the brackets, three iron rings."""
    W, H = 382, 12
    a = new(W, H)
    X, Y = K.grid(W, H)
    m = K.rect(W, H, 2, 3, W - 4, 5)
    n = K.cyl_normals_h(W, H, 5.5, 2.6)
    v = K.lambert(n, amb=0.1)
    seg = [2]
    x = 2
    rng = random.Random(55)
    while x < W - 30:
        x += rng.randint(22, 30)
        seg.append(x)
    node = np.zeros((H, W), bool)
    for sx in seg[1:]:
        node[:, sx - 1:sx + 1] = True
    v = v - 0.25 * node[...] + 0.12 * np.roll(node, 1, axis=1)
    K.paint_v(a, m, v, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], cuts=[0.25, 0.42, 0.62, 0.82])
    for sx in seg[1:]:                                                     # node ridges proud of the culm
        put(a, sx, 2, 'gold3'); put(a, sx - 1, 2, 'gold2'); put(a, sx, 8, 'gold0')
    for (sx, ln) in ((90, 14), (231, 9), (300, 18)):                     # splits along the grain
        for k in range(ln):
            put(a, sx + k, 6, 'gold0')
        put(a, sx + ln, 5, 'gold1')
    for x in range(10, W - 10, 7):                                        # faint fibre lines
        put(a, x, 7, 'gold1')
    # brackets at both ends
    for bx in (0, W - 7):
        K.board(a, bx + 1, 1, 6, 10, 'v', base=2, seed=bx * 0.1 + 1, bevel=1)
        for yy in (3, 5, 7):
            put(a, bx + 1, yy, 'paper2'); put(a, bx + 6, yy, 'paper0')     # lashing
            put(a, bx + 2, yy, 'paper1')
    # iron rings the drapes hang from
    for rx in (14, W // 2, W - 18):
        for (dx, dy, c) in ((0, 1, 'stone3'), (1, 1, 'stone2'), (2, 1, 'stone1'), (0, 2, 'stone2'), (2, 2, 'stone0'),
                            (0, 8, 'stone1'), (1, 8, 'stone0'), (2, 8, 'stone0')):
            put(a, rx + dx, dy, c)
    # moss on the top of the right bracket (damp corner)
    put(a, W - 6, 1, 'leaf2'); put(a, W - 5, 1, 'leaf3'); put(a, W - 4, 1, 'leaf2')
    return [K.finish(a)]
