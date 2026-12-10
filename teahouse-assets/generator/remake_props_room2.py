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
            put(a, x, y, c1 if k % 2 == 0 else (c2 if (k // 2) % 2 else (c3 or c2)))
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
    for cx in (7, 50):                                                 # fluted half-columns
        m = K.rect(W, H, cx - 3, 16, 7, 92)
        n = K.cyl_normals_v(W, H, cx + 0.5, 3.6)
        v = K.lambert(n, amb=0.1)
        X_, Y_ = K.grid(W, H)
        v = v - 0.28 * ((np.abs(X_ - (cx - 0.5)) < 0.6) | (np.abs(X_ - (cx + 2.5)) < 0.6))
        K.paint_v(a, m, v, ['wood0', 'wood1', 'wood2', 'wood3', 'wood4', 'wood5'],
                  cuts=[0.18, 0.34, 0.5, 0.66, 0.86])
        for (yy, hh) in ((14, 3), (106, 3)):                            # capital and base blocks
            K.board(a, cx - 4, yy, 9, hh, 'h', base=4, seed=cx + yy * 0.1, bevel=1)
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
        ca, sa = math.cos(an), math.sin(an)
        if k % 15 == 0:                                                  # bold double bars at 12, 3, 6, 9
            for r in (13.0, 12.0, 11.0, 10.0):
                put(a, cx + ca * r - sa * 0.6, cy + sa * r + ca * 0.6, 'ink')
                put(a, cx + ca * r + sa * 0.6, cy + sa * r - ca * 0.6, 'ink')
        elif k % 5 == 0:
            for r in (13.0, 12.0, 11.2):
                put(a, cx + ca * r, cy + sa * r, 'ink')
        else:
            put(a, cx + ca * 13.2, cy + sa * 13.2, 'paper1')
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
    for k in range(5):                                               # jin: a dead stub, bleached silver
        put(a, 34 + k, 36 - k // 2, 'stone4' if k < 3 else 'stone3')
    put(a, 34, 37, 'stone2'); put(a, 35, 37, 'stone1')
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
def facet_leaf(a, bx, by, tx, ty, wd, tone, ramp, tip=None):
    """A fleshy leaf as a flat plane from base (bx, by) to tip (tx, ty): one tone for its face, a lit rim
    on its upper-left edge, a dark line on its lower-right edge where it tucks under its neighbour."""
    H, W = a.shape[:2]
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy) or 1
    px_, py_ = -dy / L, dx / L
    pts = [(bx + px_ * wd * 0.5, by + py_ * wd * 0.5),
           (bx + dx * 0.55 + px_ * wd, by + dy * 0.55 + py_ * wd),
           (tx, ty),
           (bx + dx * 0.55 - px_ * wd, by + dy * 0.55 - py_ * wd),
           (bx - px_ * wd * 0.5, by - py_ * wd * 0.5)]
    m = K.poly(W, H, pts)
    m[int(round(ty)) if 0 <= int(round(ty)) < H else 0, int(round(tx)) if 0 <= int(round(tx)) < W else 0] = True
    fill(a, m, ramp[tone])
    lit = K.edge_in(m, -1, 0) & ~K.edge_in(m, 1, 0)
    dark = K.edge_in(m, 1, 0)
    fill(a, lit, ramp[min(len(ramp) - 1, tone + 1)])
    fill(a, dark, ramp[max(0, tone - 2)])
    if tip:
        put(a, tx, ty, tip)
    return m


@rprop('succulent_cup', anchor='bc')
def succulent_cup():
    """Echeveria rosette seen a little from above: fleshy pointed leaves in rings, each a plane with its
    own tone, a lit rim and a dark line where it tucks under its neighbour, pink tips; in a crackle-glazed
    celadon cup."""
    W, H = 20, 19
    a = new(W, H)
    cup, cm = K.lathe(14, 8, lambda t: 6.4 - 1.6 * t, ['teal0', 'teal1', 'teal2', 'teal3', 'haze3'],
                      spec_pow=30, spec_cols=['white'], spec_thr=0.9)
    for (x, y) in ((3, 3), (4, 4), (5, 4), (9, 5), (10, 4)):          # crackle in the glaze
        if cup[y, x, 3]:
            put(cup, x, y, 'teal1')
    JR = ('jade0', 'jade1', 'jade2', 'jade3', 'jade4', 'jade5')
    cx, cy = 9.5, 11.0
    # back row: big upright leaves; then the cup; then the front row leaning out over the rim
    back = [(-165, 7.5, 2.2, 3), (-15, 7.5, 2.2, 2), (-130, 9.6, 2.6, 4), (-50, 9.6, 2.6, 2), (-90, 10.6, 2.6, 4)]
    front = [(-152, 5.4, 2.3, 4), (-28, 5.4, 2.3, 2), (-110, 6.4, 2.3, 5), (-70, 6.4, 2.3, 3)]
    def draw(lst):
        for (deg, L, wd, tone) in lst:
            an = math.radians(deg)
            tx, ty = cx + math.cos(an) * L * 1.05, cy + math.sin(an) * L * 0.9
            bx, by = cx + math.cos(an) * 1.0, cy + math.sin(an) * 0.4
            facet_leaf(a, bx, by, tx, ty, wd, tone, JR, tip='pink3' if tone > 2 else 'pink2')
    draw(back)
    paste(a, cup, 3, 11)
    for x in range(4, 16):                                              # the rim, lit at the back
        put(a, x, 11, 'haze3' if x < 11 else 'teal3')
    draw(front)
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
    for y in range(26, 32):
        put(a, 8, y, 'ink')                                             # a bold brushed mark: a cross with a tick
    for x in range(6, 11):
        put(a, x, 28, 'ink')
    put(a, 9, 26, 'ink'); put(a, 10, 31, 'wood1'); put(a, 6, 30, 'red2'); put(a, 7, 30, 'red2')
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
    """A terracotta pot of white daisies: a round bush of leaves lit from the window, the flowers turned
    to the light, two buds, a yellowed leaf over the rim, the pot cracked and blooming with salts."""
    rng = random.Random(2060)
    W, H = 39, 46
    a = new(W, H)
    G = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')
    K.foliage(a, [(19, 19, 14, 10), (10, 22, 7, 6), (29, 21, 7.5, 6), (19, 12, 9, 6)], G, rng, leaf_len=(3, 4),
              leaf_w=1.6, spacing=2.6, under=0.4, cuts=[0.24, 0.38, 0.52, 0.66, 0.82])
    for (fx, fy) in ((11, 11), (23, 8), (30, 15), (17, 17), (7, 19), (26, 20), (15, 6)):
        daisy(a, fx, fy, 2.2)
    put(a, 33, 10, 'leaf3'); put(a, 33, 9, 'paper4'); put(a, 34, 9, 'paper3')                # buds
    put(a, 4, 14, 'leaf3'); put(a, 4, 13, 'paper3')
    leaf(a, 30, 29, 0.9, 6, 1.6, ('wood1', 'wood2', 'gold1', 'gold2'))   # a yellowed leaf over the rim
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


# ---------------------------------------------------------------- paper lanterns
def lantern(seed, torn, f, n=F8, style=None, patch=False):
    """Chochin paper lantern lit from inside, at the pack's size (48 x 84, the old art + its 1 px margin).
    The paper sags a little between the bamboo ribs, so the outline is scalloped and each band of paper
    puckers; the ribs read dark against the glow; black lacquer caps with a gold rim and a wire bail;
    the season's painted pattern wraps round the barrel and turns as it twists; a silk tassel with a
    bead swings behind; a soft halo spills onto the wall. torn: a tear with the flame showing through,
    its paper edges curling out; patch: an old paper repair."""
    import season
    from props_seating import LANTERN, _motifs, _motif_px, MOTIF_COLS, _wrap
    style = style or season.current
    S = LANTERN[style]
    W, H = 48, 84
    sw = math.sin(2 * math.pi * f / n + seed)
    twist = 0.22 * math.sin(2 * math.pi * f / n + seed + 0.8)
    flick = 0.93 + 0.07 * math.sin(2 * math.pi * f * 2 / n + seed * 3)
    off = sw * 1.4
    cx = 24 + off
    y0, y1 = 22, 66
    a = new(W, H)
    # the halo, on its own (partial alpha) so the glow spills on the wall
    halo = new(W, H)
    X, Y = K.grid(W, H)
    T = np.clip((Y - y0) / (y1 - y0), 0, 1)
    HW = 7 + 10.5 * np.sin(np.pi * T)
    d = np.maximum.reduce([np.abs(X - cx) - HW, np.where(Y < y0, y0 - Y, 0), np.where(Y > y1, Y - y1, 0)])
    hal = (d > 0) & (d < 6)
    halo[hal, :3] = K.rgb(S['halo'])
    halo[hal, 3] = (52 * (1 - d[hal] / 6) ** 1.3 * flick).astype(np.uint8)
    # cord from the beam to the bail
    for j in range(0, y0 - 5):
        put(a, 24 + off * j / (y0 - 5), j, ('paper2', 'paper1', 'paper2', 'paper0')[j % 4])
    ramp = S['ramp']
    pal = K.ramp_rgb(ramp)
    motifs = _motifs(S['motif'])
    mcols = MOTIF_COLS[S['motif']]
    Rm = 13.0
    rib_p = 5.5
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        ph = ((y - y0) % rib_p) / rib_p                     # 0 at a rib .. 1 at the next
        sag = 0.7 * math.sin(math.pi * ph)                  # the paper sags in between the ribs
        hw = 7 + 10.5 * math.sin(math.pi * t) - sag * (0.3 + 0.7 * math.sin(math.pi * t))
        for x in range(int(cx - hw - 1), int(cx + hw + 2)):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1:
                continue
            glow = (1 - u * u) * (0.55 + 0.45 * math.sin(math.pi * t)) * flick
            v = 0.12 + 0.88 * glow - 0.14 * max(0, u)
            v += 0.06 * math.sin(math.pi * ph) - 0.04          # each band of paper puckers out
            rib = ((y - y0) - 2.2 * (1 - u * u)) % rib_p < 1.0
            if rib:
                v -= 0.24
            k = int(max(0, min(len(ramp) - 1, v * len(ramp))))
            c = tuple(pal[k])
            th = math.asin(max(-1.0, min(1.0, u)))
            for (mt, mh, shape) in motifs:
                dth = _wrap(th - mt - twist)
                if abs(dth) > 0.9:
                    continue
                key = _motif_px(shape, dth * Rm, (y - y0) - mh * (y1 - y0))
                if key:
                    lo, hi = mcols[key]
                    c = K.rgb(hi if v > 0.55 else lo)
                    if rib:
                        c = K.rgb(lo)
                    break
            put(a, x, y, c)
    # a few vertical paper seams (the sheets overlap), catching the glow a touch darker
    for su in (-0.55, 0.22):
        for y in range(y0 + 3, y1 - 3):
            t = (y - y0) / (y1 - y0)
            hw = 7 + 10.5 * math.sin(math.pi * t)
            x = int(round(cx + su * hw))
            if (y * 3) % 7:
                K.tone(a, x, y, -1)
    if patch:                                           # an old repair: a square of newer, paler paper
        px0, py0 = int(cx - 9), y0 + 9
        for yy in range(py0, py0 + 7):
            for xx in range(px0, px0 + 6):
                if a[yy, xx, 3]:
                    K.tone(a, xx, yy, 1)
        for xx in range(px0, px0 + 6):
            K.tone(a, xx, py0, -1); K.tone(a, xx, py0 + 6, -1)
    if torn:                                            # a tear: the flame inside, curling paper edges
        tx, ty = int(cx + 5), y0 + 25
        for (dx, dy, c) in ((1, 0, 'fire4'), (0, 1, 'fire4'), (1, 1, 'fire5'), (2, 1, 'fire4'), (1, 2, 'fire5'),
                            (0, 2, 'fire3'), (2, 2, 'fire4'), (1, 3, 'fire4'), (0, 3, 'fire2'), (2, 3, 'fire3'),
                            (1, 4, 'fire3'), (1, 5, 'fire2')):
            put(a, tx + dx, ty + dy, c)
        for (dx, dy) in ((0, 0), (-1, 1), (-1, 2), (-1, 3), (0, 4), (0, 5), (1, 6), (3, 1), (3, 2), (3, 3), (2, 4),
                         (2, 5), (2, -1)):
            put(a, tx + dx, ty + dy, ramp[0])
        for (dx, dy) in ((-2, 2), (-2, 3), (4, 2), (4, 3), (3, 4)):              # the flaps curl out, lit
            put(a, tx + dx, ty + dy, ramp[4])
        put(a, tx - 2, ty + 4, ramp[2]); put(a, tx + 4, ty + 4, ramp[1])
    # lacquer caps: shallow drums, a gold rim where they grip the paper, a wire bail on top
    c_edge, c_lit, c_dark = S['cap']
    for (cy, top) in ((y0 - 2, True), (y1 + 1, False)):
        for y in range(cy - 2, cy + 3):
            for x in range(int(cx - 9), int(cx + 10)):
                dx = (x + 0.5 - cx) / 8.6
                if abs(dx) > 1:
                    continue
                c = c_edge if abs(dx) > 0.62 else (c_lit if dx < -0.1 else c_dark)
                if dx < -0.35 and dx > -0.6 and (y == cy - 1 if top else y == cy + 1):
                    c = 'stone3'                                  # the lacquer's shine
                if (top and y == cy + 2) or (not top and y == cy - 2):
                    c = 'gold3' if dx < -0.2 else ('gold2' if dx < 0.4 else 'gold1')
                if (top and y == cy - 2) or (not top and y == cy + 2):
                    c = c_dark if abs(dx) < 0.9 else c_edge
                put(a, x, y, c)
        for x in range(int(cx - 6), int(cx + 6), 4):                 # chips in the lacquer
            put(a, x, cy + (0 if top else 0), 'wood1')
    bx = int(round(cx))
    put(a, bx - 2, y0 - 5, 'stone2'); put(a, bx - 1, y0 - 6, 'stone3'); put(a, bx, y0 - 6, 'stone2')
    put(a, bx + 1, y0 - 6, 'stone1'); put(a, bx + 2, y0 - 5, 'stone1')
    # something tied at the top for the season
    tx0, ty0 = int(cx + 6), y0 - 3
    if style == 'spring':
        K.line(a, tx0, ty0, tx0 + 5, ty0 - 4, 'bark1')
        for (dx, dy) in ((3, -4), (5, -5), (6, -3), (2, -2)):
            put(a, tx0 + dx, ty0 + dy, 'pink4'); put(a, tx0 + dx + 1, ty0 + dy, 'pink3')
    elif style == 'winter':
        for k in range(5):
            K.line(a, tx0, ty0, tx0 + 2 + k, ty0 - 4 + k // 2, 'leaf1' if k % 2 else 'jade1')
        for (dx, dy) in ((1, 1), (3, 1), (2, 2)):
            put(a, tx0 + dx, ty0 + dy, 'scarlet2')
    elif style == 'autumn':
        for (dx, dy, c) in ((0, 0, 'red2'), (-1, 0, 'red1'), (1, 0, 'red2'), (0, -1, 'red2'), (-1, -1, 'red1'),
                            (1, -1, 'red3'), (0, 1, 'wood0')):
            put(a, tx0 - 9 + dx, ty0 - 6 + dy, c)
    elif style == 'bloodmoon':
        for (ex, ey) in ((4, -7), (6, -6), (7, -4)):
            K.line(a, tx0, ty0, tx0 + ex, ty0 + ey, 'wood2')
            put(a, tx0 + ex, ty0 + ey, 'paper3'); put(a, tx0 + ex - 1, ty0 + ey, 'paper2')
    elif style == 'rain':                                 # a teru teru bozu hung up to ask for sun
        bx_, by_ = tx0 + 3, ty0 + 6
        K.line(a, tx0, ty0, bx_, by_ - 3, 'paper2')
        for (dx, dy, c) in ((-1, -2, 'white'), (0, -2, 'white'), (1, -2, 'cloud2'), (-2, -1, 'white'), (-1, -1, 'white'),
                            (0, -1, 'white'), (1, -1, 'white'), (2, -1, 'cloud2'), (-2, 0, 'white'), (-1, 0, 'ink'),
                            (0, 0, 'white'), (1, 0, 'ink'), (2, 0, 'cloud2'), (-1, 1, 'cloud2'), (0, 1, 'scarlet2'),
                            (1, 1, 'cloud2'), (0, 2, 'scarlet2'), (-2, 2, 'white'), (2, 2, 'cloud1'), (-2, 3, 'white'),
                            (-1, 3, 'white'), (0, 3, 'cloud2'), (1, 3, 'cloud2'), (2, 3, 'cloud1'), (-3, 4, 'cloud2'),
                            (-1, 4, 'white'), (1, 4, 'cloud1'), (3, 4, 'cloud1')):
            put(a, bx_ + dx, by_ + dy, c)
    elif style == 'eclipse':                              # a little brass sun hung on the cord
        for (dx, dy, c) in ((0, -1, 'gold3'), (-1, 0, 'gold3'), (0, 0, 'gold4'), (1, 0, 'gold2'), (0, 1, 'gold2'),
                            (-2, 0, 'gold1'), (2, 0, 'gold1'), (0, -2, 'gold1'), (0, 2, 'gold1'), (-1, -1, 'gold2'),
                            (1, 1, 'gold1')):
            put(a, tx0 + 2 + dx, ty0 - 3 + dy, c)
    # tassel: cord, gold bead, a knot, then the silk skirt of strands, swinging behind
    t_a, t_b, t_c = S['tassel']
    tx = cx + sw * 1.2
    for j in range(3):
        put(a, round(cx), y1 + 4 + j, 'gold1' if j % 2 else 'gold2')
    put(a, round(tx), y1 + 7, 'gold4'); put(a, round(tx) + 1, y1 + 7, 'gold2')
    put(a, round(tx), y1 + 8, 'gold2'); put(a, round(tx) + 1, y1 + 8, 'gold1')
    for j in range(9):
        sx = tx + sw * j * 0.16
        wdt = 1 if j < 1 else 2
        for k in range(-wdt, wdt + 1):
            c = t_a if k < -0 else (t_b if k == 0 else t_c)
            if j == 8 and k % 2:
                continue                                    # ragged strand ends
            put(a, round(sx) + k, y1 + 9 + j, c)
        if j == 1:
            for k in range(-2, 3):
                put(a, round(sx) + k, y1 + 9 + j, 'gold2' if k < 1 else 'gold1')      # the wrapped neck
    body = K.finish(a)
    out = new(W, H)
    paste(out, halo)
    paste(out, body)
    return out


@rprop('paper_lantern_a', anchor='none', shadow='drop_far')
def paper_lantern_a():
    return [lantern(2020, False, f) for f in range(F8)]


@rprop('paper_lantern_b', anchor='none', shadow='drop_far')
def paper_lantern_b():
    return [lantern(2021, True, f, patch=True) for f in range(F8)]


# ---------------------------------------------------------------- ceramics
GLAZE = ['stone1', 'stone2', 'stone3', 'paper3', 'paper4', 'white']
TEA = {
    'black': ['red0', 'red1', 'copper1', 'copper2', 'copper3'],
    'green': ['leaf1', 'leaf2', 'gold1', 'gold2', 'gold3'],
    'matcha': ['leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'],
}


def opening(a, cx, cy, rx, ry, lip=('paper4', 'white'), wall=('stone2', 'stone3'), liquid=None, level=0.35,
            refl=True):
    """The mouth of a cup or pot seen from a little above: a lit lip, the inner wall (its back half lit,
    the front in shade), and a liquid surface with the window reflected in it."""
    H, W = a.shape[:2]
    X, Y = K.grid(W, H)
    d = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    outer = d <= 1
    inner = ((X - cx) / (rx - 1.2)) ** 2 + ((Y - cy) / max(0.8, ry - 0.9)) ** 2 <= 1
    lipm = outer & ~inner
    fill(a, lipm & (Y < cy), lip[1])
    fill(a, lipm & (Y >= cy), lip[0])
    fill(a, inner & (Y < cy - ry * 0.15), wall[1])
    fill(a, inner & (Y >= cy - ry * 0.15), wall[0])
    if liquid:
        lr = rx - 1.6
        liq = ((X - cx) / lr) ** 2 + ((Y - (cy + ry * level * 0.5)) / max(0.7, ry - 1.2)) ** 2 <= 1
        liq &= inner
        v = 0.55 - 0.3 * np.clip((X - cx) / lr, -1, 1) - 0.2 * ((Y - cy) / ry)
        K.paint_v(a, liq, v, liquid, cuts=[0.3, 0.45, 0.6, 0.75][:len(liquid) - 1], clean=False)
        # a dark meniscus ring where the tea meets the glaze
        ring = liq & ~K.erode(liq)
        fill(a, ring & (Y < cy + ry * 0.3), liquid[0])
        if refl:                                             # the window, reflected: a small bright pane
            for (dx, dy) in ((-3, -0.5), (-2, -0.5), (-3, 0.5), (-1, -0.5)):
                if liq[int(cy + dy), int(cx + dx)]:
                    put(a, cx + dx, cy + dy, liquid[-1])
    return outer


def teacup(tea='black', seed=1):
    """Cup on its saucer: the saucer a hand-shaped oval with a blue line round its rim and its well, the cup
    a thrown bowl with a lip, a hairline crack stained with tea, a chip; a loop handle; the tea with the
    window reflected in it."""
    rng = random.Random(seed)
    W, H = 46, 34
    a = new(W, H)
    X, Y = K.grid(W, H)
    cx = 21.5
    # saucer
    sy, srx, sry = H - 7.5, 21.0, 5.6
    sau = ((X - cx - 1.5) / srx) ** 2 + ((Y - sy) / sry) ** 2 <= 1
    thick = ((X - cx - 1.5) / srx) ** 2 + ((Y - sy - 1.4) / sry) ** 2 <= 1
    fill(a, thick & ~sau, 'stone2')
    v = 0.8 - 0.5 * np.clip((Y - (sy - sry)) / (2 * sry), 0, 1) - 0.12 * ((X - cx) / srx)
    K.paint_v(a, sau, v, ['stone2', 'stone3', 'paper3', 'paper4', 'white'], cuts=[0.2, 0.35, 0.5, 0.65])
    well = ((X - cx - 1) / 12.0) ** 2 + ((Y - sy + 0.4) / 3.2) ** 2 <= 1
    ring = well & ~K.erode(well)
    fill(a, ring & (Y < sy), 'stone3'); fill(a, ring & (Y >= sy), 'white')
    rimline = sau & ~(((X - cx - 1.5) / (srx - 1.6)) ** 2 + ((Y - sy) / (sry - 1.0)) ** 2 <= 1)
    edge = sau & ~K.erode(sau)
    fill(a, rimline & ~edge, 'indigo2')
    fill(a, rimline & ~edge & (Y > sy + 1), 'indigo1')
    for x in (35, 36):                                             # a chip out of the saucer's rim
        put(a, x, int(sy + sry) - 1, None); put(a, x, int(sy + sry) - 2, 'paper2')
    # cup body
    top, bot = 8, H - 10
    body, bm = K.lathe(30, bot - top + 1, lambda t: 13.6 - 4.4 * t ** 1.6, GLAZE, spec_pow=40, spec_thr=0.88,
                       spec_cols=['white'], seed=seed, amb=0.5, kd=0.72, cuts=[0.2, 0.3, 0.46, 0.74, 1.04])
    paste(a, body, int(cx - 15), top)
    for x in range(int(cx - 9), int(cx + 10)):                    # foot ring, its shadow in the well
        put(a, x, bot + 1, 'stone2')
    put(a, cx - 9, bot + 1, 'stone3')
    # handle
    hx = cx + 13
    for k in range(36):
        an = math.radians(-80 + k * 160 / 35)
        for th in (0, 1, 2):
            x = hx + math.cos(an) * (5.2 + th * 0.9)
            y = top + 7 + math.sin(an) * (4.8 + th * 0.6)
            c = ['white', 'paper3', 'stone2'][th] if an < 0.1 else ['paper3', 'stone3', 'stone1'][th]
            put(a, x, y, c)
    # hairline crack with tea stain, glaze pinholes
    x = cx + 5
    for y in range(top + 3, top + 12):
        put(a, x, y, 'stone2' if y % 3 else TEA[tea][1])
        if y % 3 == 0:
            x += 1
    for (px_, py_) in ((cx - 7, top + 9), (cx + 2, top + 13), (cx - 3, top + 6)):
        put(a, px_, py_, 'paper2')
    opening(a, cx, top, 13.6, 3.9, liquid=TEA[tea])
    put(a, cx + 8, top - 3, 'paper2'); put(a, cx + 9, top - 3, None)                  # chip in the lip
    put(a, cx + 3, top + 1, TEA[tea][0]); put(a, cx + 4, top + 1, TEA[tea][1])         # a floating leaf
    return K.finish(a)


@rprop('teacup_black_tea', anchor='bc')
def teacup_black_tea():
    return [teacup('black', 1)]


@rprop('teacup_green_tea', anchor='bc')
def teacup_green_tea():
    return [teacup('green', 2)]


@rprop('yunomi_matcha_seat', anchor='bc')
def yunomi_matcha_seat():
    """Tall handleless yunomi: thrown ribs, a cream glaze with the brown iron glaze dipped over its foot
    (a drip running down), a lit glint, unglazed foot; matcha with a pale foam."""
    W, H = 22, 30
    a = new(W, H)
    top, bot = 5, H - 3
    body, bm = K.lathe(20, bot - top + 1, lambda t: 8.6 + 0.9 * math.sin(math.pi * t) - 0.6 * t,
                       ['wood1', 'wood3', 'paper2', 'paper3', 'paper4'], spec_pow=40, spec_cols=['white'],
                       spec_thr=0.9, seed=3)
    rows, cols_ = np.nonzero(bm)
    dip = 13 + (np.arange(20) % 7 == 3) * 3 + (np.arange(20) % 9 == 5) * 2
    for y, x in zip(rows, cols_):
        if y >= dip[x]:
            c = tuple(body[y, x, :3])
            r = K.LOOKUP.get(c)
            if r and r[0] == 'paper':
                body[y, x, :3] = K.rgb(('wood1', 'wood2', 'wood3', 'copper2', 'copper3')[r[1]])
            elif r and r[0] == 'wood':
                body[y, x, :3] = K.rgb('wood0' if r[1] < 2 else 'wood1')
    for y in range(4, bot - top - 2, 4):                           # throwing ribs: soft grooves
        for x in range(2, 18):
            if bm[y, x]:
                body[y, x, :3] = K.step(tuple(body[y, x, :3]), -1)
    paste(a, body, 1, top)
    for x in range(4, 18):                                         # bare clay foot
        put(a, x, bot + 1, 'copper1' if x < 11 else 'wood1')
    opening(a, 11, top, 8.6, 2.6, lip=('paper3', 'paper4'), wall=('wood3', 'paper2'), liquid=TEA['matcha'], refl=False)
    for (dx, dy) in ((-3, 0), (1, 1), (3, 0), (-1, -1), (0, 0)):
        put(a, 11 + dx, top + dy, 'leaf5')                          # foam
    return [K.finish(a)]


@rprop('sugar_pot', anchor='bc')
def sugar_pot():
    """Lidded indigo sugar pot: a squat glazed body with a white slip band, a domed lid with a knob, a notch
    in the lid where a little bamboo spoon pokes out, glaze pooling dark at the foot."""
    W, H = 24, 22
    a = new(W, H)
    IND = ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4']
    body, bm = K.lathe(22, 13, lambda t: 10.6 * math.sqrt(max(0.12, 1 - (t * 0.85) ** 2)), IND, spec_pow=40,
                       spec_cols=['white'], spec_thr=0.88, seed=5)
    for x in range(22):
        for y in (5,):
            if bm[y, x]:
                body[y, x, :3] = K.rgb('paper4' if x < 9 else ('paper3' if x < 16 else 'stone3'))
        if bm[12, x]:
            body[12, x, :3] = K.rgb('indigo0')
    paste(a, body, 1, 8)
    lid, lm = K.lathe(18, 4, lambda t: 6 + 3 * t, IND, spec_pow=30, spec_cols=['white'], spec_thr=0.86)
    paste(a, lid, 3, 5)
    for x in range(3, 21):
        put(a, x, 8, 'indigo1')                                     # the lid's shadow line
    kn = K.ell(W, H, 12, 4, 2.2, 1.8)
    K.dome(a, kn, IND, R=2, spec_pow=20, spec_cols=['white'], spec_thr=0.9)
    # the spoon in its notch
    K.line(a, 17, 6, 21, 1, 'gold2'); K.line(a, 18, 6, 22, 1, 'gold1')
    put(a, 21, 1, 'gold3')
    return [K.finish(a)]


@rprop('bud_vase', anchor='bc')
def bud_vase():
    """Slender celadon bud vase, crackled, with wild grasses: a stem of purple vetch, a white star flower, a
    yellow buttercup and a seed head of grass bending out."""
    W, H = 19, 42
    a = new(W, H)
    body, bm = K.lathe(15, 21, lambda t: 6.8 * (0.42 + 0.58 * math.sin(math.pi * min(1, 0.12 + t))), O_CEL,
                       spec_pow=40, spec_cols=['white'], spec_thr=0.88, seed=7)
    for (x, y) in ((4, 9), (5, 10), (6, 10), (9, 13), (10, 14), (5, 16)):
        if bm[y, x]:
            put(body, x, y, 'jade1')
    paste(a, body, 2, 20)
    put(a, 8, 20, 'jade4'); put(a, 10, 20, 'jade2')
    stems = [((9, 20), (5, 9), (3, 4), 'purp'), ((10, 20), (10, 8), (11, 1), 'white'), ((10, 20), (14, 11), (16, 6), 'gold'),
             ((9, 20), (13, 6), (17, 1), 'grass')]
    for (p0, p1, p2, kind) in stems:
        K.line(a, *p0, *p1, 'leaf1'); K.line(a, *p1, *p2, 'leaf2')
        x, y = p2
        if kind == 'purp':
            for (dx, dy, c) in ((0, 0, 'purp3'), (1, 1, 'purp2'), (0, 2, 'purp3'), (1, 3, 'purp1'), (-1, 1, 'purp2')):
                put(a, x + dx, y + dy, c)
        elif kind == 'white':
            for (dx, dy, c) in ((0, -1, 'white'), (-1, 0, 'white'), (1, 0, 'paper3'), (0, 1, 'paper3'), (0, 0, 'gold3')):
                put(a, x + dx, y + dy, c)
        elif kind == 'gold':
            for (dx, dy, c) in ((0, 0, 'gold4'), (1, 0, 'gold3'), (0, 1, 'gold2'), (1, 1, 'gold1')):
                put(a, x + dx, y + dy, c)
        else:
            for k in range(4):
                put(a, x - k // 2, y + k, 'paper3' if k % 2 else 'gold2')
    put(a, 6, 14, 'leaf3'); put(a, 5, 13, 'leaf3'); put(a, 12, 13, 'leaf2')
    return [K.finish(a)]


O_CEL = ['jade0', 'jade1', 'jade2', 'jade3', 'jade4', 'jade5']


@rprop('dango_plate', anchor='bc')
def dango_plate():
    """An oval plate (white glaze, an indigo line round the rim) with two hanami dango skewers: pink, white
    and green balls, each lit as a soft sphere with a sheen, on split bamboo sticks; a crumb, a sauce smear."""
    W, H = 47, 19
    a = new(W, H)
    X, Y = K.grid(W, H)
    cx, cy, rx, ry = 23.5, 13.5, 22.0, 4.2
    th = ((X - cx) / rx) ** 2 + ((Y - cy - 1.2) / ry) ** 2 <= 1
    pl = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1
    fill(a, th & ~pl, 'stone2')
    v = 0.75 - 0.35 * np.clip((Y - (cy - ry)) / (2 * ry), 0, 1)
    K.paint_v(a, pl, v, ['stone3', 'paper3', 'paper4', 'white'], cuts=[0.35, 0.5, 0.62])
    rim = pl & ~(((X - cx) / (rx - 1.5)) ** 2 + ((Y - cy) / (ry - 1)) ** 2 <= 1)
    fill(a, rim & ~(pl & ~K.erode(pl)), 'indigo2')
    put(a, 30, 15, 'red1'); put(a, 31, 15, 'copper1'); put(a, 32, 15, 'red1')            # a smear of sauce
    put(a, 12, 15, 'paper2')
    for k, y in enumerate((5, 9)):
        x0, x1 = 5 + k * 2, 42 + k * 2
        K.line(a, x0, y + 5, x1, y, 'gold2'); K.line(a, x0, y + 6, x1, y + 1, 'gold1')
        for i, ramp in enumerate((['pink1', 'pink2', 'pink3', 'pink4'], ['paper2', 'paper3', 'paper4', 'white'],
                                  ['leaf2', 'leaf3', 'leaf4', 'leaf5'])):
            bx = 12 + i * 9 + k * 3
            by = y + 5 - (bx - x0) * 5 / (x1 - x0) - 1
            m = K.ell(W, H, bx, by, 4.4, 3.8)
            K.dome(a, m, ramp, R=3, spec_pow=30, spec_thr=0.88, spec_cols=['white'])
            K.darken_mask(a, K.edge_in(m, 1, 0) | K.edge_in(m, 0, 1), -1)
    return [K.finish(a)]


@rprop('service_bell', anchor='bc')
def service_bell():
    """Brass call bell on a turned wooden base: the dome lit with a hot glint and the room reflected dark
    along its belly, tarnish and green verdigris patches, the plunger on top, a worn base."""
    W, H = 30, 21
    a = new(W, H)
    K.board(a, 1, 14, 28, 5, 'h', base=2, seed=3.3, bevel=1)
    for x in range(2, 28):
        put(a, x, 14, 'wood5' if x < 18 else 'wood4')
    X, Y = K.grid(W, H)
    dm = K.ell(W, H, 15, 14.5, 11.5, 11.5) & (Y < 14)
    K.dome(a, dm, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=8, spec_pow=26, spec_thr=0.84,
           spec_cols=['gold4', 'white'])
    for x in range(5, 26):
        put(a, x, 12, 'gold1' if x > 10 else 'gold2')               # the room, reflected along the belly
    for (px_, py_) in ((21, 8), (22, 9), (8, 11), (23, 11)):        # verdigris
        put(a, px_, py_, 'teal2'); put(a, px_ + 1, py_, 'teal1')
    for x in range(5, 26):
        put(a, x, 13, 'gold0')
    put(a, 14, 2, 'gold3'); put(a, 15, 2, 'gold2'); put(a, 14, 1, 'gold4'); put(a, 15, 1, 'gold3')
    put(a, 13, 1, 'gold2'); put(a, 16, 1, 'gold1')
    return [K.finish(a)]


@rprop('teapot_customer', anchor='bc')
def teapot_customer():
    """White glazed teapot with a cobalt band: a round thrown body, crazing in the glaze, a lid with a knob
    and its steam hole, a swan-neck spout (a brown drip down it, a chip at the tip), a loop handle."""
    W, H = 54, 40
    a = new(W, H)
    cx, y0, y1 = 25, 12, H - 3
    body, bm = K.lathe(36, y1 - y0 + 1, lambda t: 17 * (0.45 + 0.55 * math.sin(math.pi * min(1, 0.06 + t * 0.9)) ** 0.7),
                       GLAZE, spec_pow=40, spec_thr=0.86, spec_cols=['white'], seed=11, amb=0.5, kd=0.72,
                       cuts=[0.2, 0.3, 0.46, 0.74, 1.04])
    for y in (13, 14):
        for x in range(36):
            if bm[y, x]:
                body[y, x, :3] = K.rgb('indigo3' if x < 12 else ('indigo2' if x < 26 else 'indigo1'))
    for (x, y) in ((8, 6), (9, 7), (10, 7), (11, 8), (20, 20), (21, 21), (22, 21), (27, 9), (28, 10)):
        if bm[y, x]:
            body[y, x, :3] = K.step(tuple(body[y, x, :3]), -1)       # crazing
    # spout, behind the body edge
    for k in range(15):
        t = k / 14
        x, y = cx + 15 + k, y0 + 15 - t * 12 - t * t * 2
        for d in range(-3, 4):
            r = 2.9 * (1 - t * 0.5)
            if abs(d) > r:
                continue
            put(a, x, y + d, 'white' if d < -0.5 * r else ('paper4' if d < 0.3 * r else ('paper3' if d < 0.8 * r else 'stone3')))
    put(a, cx + 29, y0, 'paper2'); put(a, cx + 30, y0 + 1, 'stone2')
    for k in range(5):
        put(a, cx + 26 - k // 2, y0 + 2 + k, 'copper2' if k < 3 else 'copper1')  # a tea drip
    # handle
    for k in range(28):
        an = math.radians(100 + k * 160 / 27)
        for th in (0, 1, 2):
            x = cx - 16 + math.cos(an) * (6 + th * 0.9)
            y = y0 + 12 + math.sin(an) * (7 + th * 0.7)
            put(a, x, y, ['white', 'paper3', 'stone2'][th] if an < math.radians(200) else ['paper3', 'stone3', 'stone1'][th])
    paste(a, body, cx - 18, y0)
    # lid
    lid, lm = K.lathe(24, 5, lambda t: 8 + 3.6 * t, GLAZE, spec_pow=30, spec_cols=['white'], spec_thr=0.86,
                      amb=0.5, kd=0.72, cuts=[0.2, 0.3, 0.46, 0.74, 1.04])
    paste(a, lid, cx - 12, y0 - 4)
    for x in range(cx - 12, cx + 12):
        put(a, x, y0 + 1, 'stone2')
    kn = K.ell(W, H, cx, y0 - 5, 2.4, 2.2)
    K.dome(a, kn, GLAZE, R=2, spec_pow=20, spec_cols=['white'], spec_thr=0.9)
    put(a, cx + 5, y0 - 2, 'stone1')                                  # steam hole
    return [K.finish(a)]


@rprop('menu_tent_card', anchor='bc')
def menu_tent_card():
    """A folded paper card standing on the counter: the front face lit, the back face in shade, brushed runes
    (TEA, MENU), a red seal at the top, a tea ring stain, a dog-eared corner."""
    W, H = 32, 35
    a = new(W, H)
    front = K.poly(W, H, [(2, 33), (16, 1), (24, 33)])
    back = K.poly(W, H, [(16, 1), (30, 33), (24, 33)])
    X, Y = K.grid(W, H)
    K.paint_v(a, back, 0.4 - 0.1 * (Y / H), ['paper1', 'paper2', 'paper3'], cuts=[0.25, 0.5])
    K.paint_v(a, front, 0.8 - 0.2 * (Y / H) - 0.06 * (X / W), ['paper2', 'paper3', 'paper4'], cuts=[0.5, 0.66])
    for k in range(33):                                             # the fold, crisp
        put(a, 16 + k * 8 / 32, 1 + k, 'paper4' if k % 4 else 'white')
    K.line(a, 2, 33, 16, 1, 'paper4')
    rng = random.Random(2070)
    runes_h(a, 10, 14, 'TEA', 'red2', bleed='red1')
    runes_h(a, 8, 22, 'MEN', 'wood1')
    lacquer_seal(a, 13, 5, 5, 5, '', rng, chip=False)
    for an in range(0, 360, 18):                                    # a tea ring
        if 30 < an < 120:
            continue
        put(a, 9 + 3 * math.cos(math.radians(an)), 28 + 1.8 * math.sin(math.radians(an)), 'paper1')
    put(a, 3, 32, 'paper2'); put(a, 4, 31, 'paper1'); put(a, 3, 31, None)   # dog-ear
    return [K.finish(a)]


@rprop('steam_cup', anchor='none', shadow='none')
def steam_cup():
    """Three thin wisps of steam curling up, thickening and breaking into puffs as they rise (8 frames)."""
    frames = []
    W, H = 18, 32
    for f in range(F8):
        a = new(W, H)
        for k in range(3):
            ph = f * 2 * math.pi / F8 + k * 2.1
            for j in range(4, H - 3):
                t = (j - 4) / (H - 7)
                x = 9 + math.sin(j * 0.32 + ph) * (0.8 + t * 3.2) + (k - 1) * 2.6
                y = H - 1 - j
                seg = (j + f * 3 + k * 7) % 12
                if seg < 8 - int(t * 3):
                    c = 'white' if t < 0.25 else ('cloud2' if t < 0.6 else 'cloud1')
                    put(a, x, y, c)
                    if 0.3 < t < 0.8 and seg in (2, 3):
                        put(a, x + 1, y, 'cloud1' if t > 0.5 else 'cloud2')
        frames.append(a)
    return frames


@rprop('wind_chime', anchor='none', shadow='drop')
def wind_chime():
    """Glass furin: a bell of thin glass painted inside with a red goldfish and green weed, a rim catching
    the light, a brass clapper, and the paper tanzaku that catches the breeze, twisting (8 frames)."""
    frames = []
    W, H = 24, 58
    for f in range(F8):
        a = new(W, H)
        sw = math.sin(2 * math.pi * f / F8)
        for j in range(1, 5):
            put(a, 12, j, 'paper1' if j % 2 else 'paper2')
        X, Y = K.grid(W, H)
        bell = K.ell(W, H, 12, 14, 8, 10) & (Y < 17)
        n = K.dome_normals(bell, R=5)
        v = K.lambert(n, amb=0.3)
        K.paint_v(a, bell, v, ['sky1', 'sky2', 'sky3', 'sky4'], cuts=[0.4, 0.6, 0.8],
                  spec=K.specular(n, 30), spec_thr=0.85, spec_cols=['white'])
        for (x, y, c) in ((8, 10, 'red3'), (9, 10, 'red4'), (9, 11, 'red3'), (10, 11, 'red2'), (7, 11, 'red2'),
                          (14, 9, 'leaf3'), (15, 10, 'leaf2'), (14, 11, 'leaf2'), (12, 13, 'gold3'), (16, 12, 'leaf2')):
            put(a, x, y, c)
        for x in range(4, 21):
            put(a, x, 16, 'sky3' if x < 14 else 'sky2')               # the rim
        put(a, 7, 7, 'white'); put(a, 8, 6, 'white')
        put(a, 12 + round(sw), 17, 'gold3'); put(a, 12 + round(sw), 18, 'gold1')
        for j in range(19, 27):
            put(a, 12 + round(sw * (j - 18) / 5), j, 'paper1')
        sx = 12 + sw * 2.4
        for j in range(27, 55):
            t = (j - 27) / 28
            x = sx + sw * 3 * t * t
            turn = math.sin(2 * math.pi * f / F8 + t * 2)
            wdt = 4 if abs(turn) > 0.3 else 2
            for d in range(wdt):
                c = ('paper4' if turn > 0 else 'paper3') if d < wdt - 1 else 'paper2'
                put(a, x - wdt // 2 + d, j, c)
        if True:
            rune(a, int(round(sx)) - 1, 32, 'W', 'red2')
            rune(a, int(round(sx + sw * 0.4)) - 1, 39, 'I', 'red2')
        frames.append(K.finish(a))
    return frames


@rprop('fern_pot', anchor='bc')
def fern_pot():
    """A Boston fern spilling over a chipped clay pot: arching fronds with paired leaflets, lighter at the
    tips, a brown dead frond, the pot's rim worn and mossy."""
    rng = random.Random(2050)
    W, H = 34, 24
    big = new(48, 40)
    for k in range(15):
        an = math.pi + (k + 0.5) * math.pi / 15 + rng.uniform(-0.08, 0.08)
        ln = rng.randint(15, 21)
        dead = k == 10
        for j in range(ln):
            t = j / ln
            x = 24 + math.cos(an) * j
            y = 24 + math.sin(an) * j * 0.8 + j * j * 0.045
            put(big, x, y, 'wood2' if dead else 'leaf1')
            if j % 2 == 0 and j > 1:
                for side in (-1, 1):
                    la = an + side * 1.25 + 0.3
                    L = 3.4 * (1 - 0.55 * t)
                    for s_ in range(1, int(L) + 2):
                        c = ('wood3' if dead else ('leaf4' if t > 0.55 else 'leaf3')) if side < 0 else \
                            ('wood2' if dead else ('leaf2' if t < 0.5 else 'leaf3'))
                        put(big, x + math.cos(la) * s_, y + math.sin(la) * s_, c)
    pot = clay_pot(20, 15, ramp=('wood0', 'wood1', 'wood2', 'copper1', 'copper2', 'copper3'), seed=7)
    paste(big, pot, 14, 24)
    big = K.finish(big)
    return [big]
