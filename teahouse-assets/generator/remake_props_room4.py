"""Remake of the room-4 (traveler's bedroom) props, at the pack's own pixel size.

Same things, same places and sizes as the pack, drawn again with bolder shapes, real volume and more
hand-placed detail: the woven rug, the dark under the bed, the messy desk and its candle, the leaning
bookshelf, the things on the walls (map, sketch, shelf, mirror, pegs with rope and satchel, herbs), the big
red lantern, the staff, the books and papers on the floor, the ficus. The cloth (moon-window curtain, cloak,
noren, the chair's scarf) is in remake_props_room4_cloth.py, the silk bed in remake_props_room4_bed.py,
the black axolotl-frog in remake_props_room4_axolotl.py."""
import math
import random
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new, fill, paste
from remake_props_room2 import rune, runes_h, runes_v, cord, lantern, leaf, clay_pot, needle_pad, bark_limb
from pixel import PAL, RAMPS

F8 = 8


# ---------------------------------------------------------------- the rug
@rprop('woven_rug', anchor='none', shadow='none')
def woven_rug():
    """Old woven rug in perspective: a faded madder field with a lattice of small diamonds, a stepped
    lozenge medallion (gold, cream, jade, a red heart), indigo border bands with a running hook motif,
    cream guard stripes; the wool in knot rows; a path worn pale by feet where the warp shows through; a
    soft fold across it; a frayed, knotted fringe along the front."""
    w, h = 270, 46
    a = new(w, h)
    rows = h - 4
    cx = w / 2
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    t = Y / (rows - 1)
    half = 112 + 23 * t
    u = (X + 0.5 - (cx - half)) / (2 * half)                 # 0..1 across
    v = t                                                    # 0 back .. 1 front
    inside = (u >= 0) & (u <= 1) & (Y < rows)
    # distance to the edge in "rug pixels": across scales with the row's width, depth with the rows
    du = np.minimum(u, 1 - u) * 2 * half
    dv = np.minimum(v, 1 - v) * (rows - 1) * 2.3
    b = np.minimum(du, dv)
    col = np.full((h, w), -1)
    # palette slots: 0 indigo dark, 1 indigo, 2 cream, 3 red dark, 4 red, 5 red light, 6 gold, 7 jade, 8 paper dark
    col[b < 2] = 0
    band = (b >= 2) & (b < 8)
    # the running hook motif in the border: a cream S every 10 px along the band
    along = np.where(du < dv, Y * 3.0 + (u > 0.5) * 5, X)
    zig = np.abs(((along / 8.0) % 1) - 0.5) * 2
    hook = band & (np.abs((b - 2.5) / 5.0 - zig) < 0.2)
    col[band] = 1
    col[hook] = 2
    col[(b >= 8) & (b < 10)] = 2
    dots = (b >= 8) & (b < 10) & ((np.floor(X / 3) + np.floor(Y)) % 4 == 0)
    col[dots] = 3
    col[(b >= 10) & (b < 12)] = 0
    field = b >= 12
    # field: madder with a lattice of small diamonds
    fu, fv = (u - 0.5) * 2 * half, (v - 0.5) * (rows - 1) * 2.3
    lat = (np.abs(((fu / 9.0) % 2) - 1) + np.abs(((fv / 9.0) % 2) - 1))
    col[field] = 4
    col[field & (lat < 0.28)] = 3
    col[field & (lat > 1.75)] = 5
    # the medallion: a stepped lozenge (steps of 3 px), gold, cream, jade, a red heart with a cross
    lz = np.abs(fu) / 44.0 + np.abs(fv) / 30.0
    lzs = np.floor(np.abs(fu) / 3) * 3 / 44.0 + np.floor(np.abs(fv) / 2) * 2 / 30.0
    col[field & (lzs < 1.0)] = 6
    col[field & (lzs < 0.86)] = 2
    col[field & (lzs < 0.78)] = 1
    col[field & (lzs < 0.66)] = 7
    col[field & (lzs < 0.3)] = 6
    col[field & (lzs < 0.18)] = 3
    cross = field & (lzs < 0.18) & ((np.abs(fu) < 1.2) | (np.abs(fv) < 0.8))
    col[cross] = 2
    # hooked arms on the medallion's long axis
    arm = field & (np.abs(fv) < 1.5) & (np.abs(fu) > 44) & (np.abs(fu) < 56)
    col[arm] = 6
    col[arm & (np.abs(fu) > 52) & (np.abs(fv) < 0.6)] = 2
    ramps = {0: ['indigo0', 'indigo0', 'indigo1', 'indigo1'], 1: ['indigo0', 'indigo1', 'indigo2', 'indigo3'],
             2: ['paper1', 'paper2', 'paper3', 'paper4'], 3: ['red0', 'red0', 'red1', 'red2'],
             4: ['red0', 'red1', 'red2', 'red3'], 5: ['red1', 'red2', 'red3', 'red4'], 6: ['gold0', 'gold1', 'gold2', 'gold3'],
             7: ['jade0', 'jade1', 'jade2', 'jade3']}
    tone = np.full((h, w), 1.8)
    # knot rows: every other row, every other two-pixel knot sits a tone down - the wool's grain
    tone -= 0.75 * ((Y % 2 == 1) & ((np.floor(X / 2) + Y // 2) % 2 == 0))
    # the light from the moon window on the left
    tone += 0.3 * (1 - u) * (1 - v * 0.5) - 0.1
    # the worn path: pale, and in the middle of it the cream warp shows through in dashes
    path = np.abs(u - 0.62 - 0.1 * (v - 0.5))
    tone += 0.9 * np.clip(0.14 - path, 0, 0.14) / 0.14
    warp = (path < 0.03) & (X % 4 == 0) & (Y % 4 == 1) & field & (v > 0.25) & (v < 0.85)
    # a soft fold across
    fold = (u - 0.3) - (v - 0.5) * 0.4
    tone += np.where((fold > 0) & (fold < 0.02), 0.9, 0) - np.where((fold >= 0.02) & (fold < 0.045), 0.9, 0)
    idx = np.clip(np.round(tone), 0, 3).astype(int)
    for k, rp in ramps.items():
        sel = inside & (col == k)
        pal = K.ramp_rgb(rp)
        a[sel, :3] = pal[idx[sel]]
        a[sel, 3] = 255
    a[warp & inside, :3] = K.rgb('paper2')
    # a scorch from a dropped candle and a tea stain
    for (sx, sy, r, c) in ((70, 14, 2.5, 'red0'), (196, 30, 3.2, 'wood1')):
        m = K.ell(w, h, sx, sy, r * 1.6, r) & inside
        ring = m & ~K.erode(m)
        fill(a, ring, c)
    # fringe: knotted bunches of cream warp along the front, some longer, a few lost
    y0 = rows
    xs = range(int(cx - 135) + 1, int(cx + 135), 2)
    for i, x in enumerate(xs):
        if (i * 7) % 23 == 5:
            continue
        ln = 2 + (i * 5) % 3 + (1 if (i // 4) % 3 == 0 else 0)
        for k in range(ln):
            put(a, x, y0 + k, 'paper3' if k < ln - 1 else 'paper1')
        if i % 4 == 0:
            put(a, x, y0, 'paper1')                                  # a knot where the bunch is tied
    return [a]


# ---------------------------------------------------------------- under the bed
@rprop('under_bed_dark', anchor='none', shadow='none')
def under_bed_dark():
    """The dark under the bed: deepest under the quilt, soft at the legs, fading toward the front; a pair of
    dust bunnies and a lost button just catch the light at its edge."""
    w, h = 226, 40
    a = new(w, h)
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    ex = np.minimum(X, w - 1 - X) / 12.0
    t = Y / (h - 1)
    al = 240 * np.clip(ex, 0, 1) * np.where(t < 0.5, 1.0, np.clip(1 - (t - 0.5) / 0.5, 0, 1) ** 1.4)
    al = np.round(al / 24) * 24                                      # stepped, not a smooth airbrush
    a[..., :3] = PAL['ink']
    a[..., 3] = np.clip(al, 0, 255).astype(np.uint8)
    for (bx, by) in ((26, 27), (190, 25)):                           # dust bunnies
        for (dx, dy, c) in ((0, 0, 'smoke1'), (1, 0, 'smoke2'), (2, 0, 'smoke1'), (1, -1, 'smoke1'), (-1, 0, 'smoke0'),
                            (3, 1, 'smoke0'), (0, 1, 'smoke0'), (1, 1, 'smoke0')):
            put(a, bx + dx, by + dy, c)
    put(a, 148, 30, 'gold1'); put(a, 149, 30, 'gold0')                 # a lost button
    return [a]


# ---------------------------------------------------------------- desk
def _book_open(a, x0, y0, x1, y1, rng):
    """An open book lying on the desk, seen from above: two page blocks curving into the gutter, lines of
    script, a ribbon."""
    W_ = x1 - x0
    mid = x0 + W_ // 2
    for x in range(x0, x1):
        u = (x - x0) / W_
        sag = 2.2 * math.sin(math.pi * min(u, 1 - u) * 2) ** 0.5 if u not in (0, 1) else 0
        top = y0 + int(round(2.5 - sag * 0.6 + (1 if x < mid else 0) * 0))
        for y in range(top, y1):
            gut = abs(x - mid)
            c = 'paper4' if gut > 3 else ('paper3' if gut > 1 else 'paper2')
            if x < mid and gut > 3 and x < x0 + 3:
                c = 'paper3'
            put(a, x, y, c)
        put(a, x, y1, 'paper1')
        put(a, x, y1 + 1, 'paper0' if x % 2 else 'paper1')            # page edges
    for yy in range(y0 + 5, y1 - 2, 2):
        for (sx, ex) in ((x0 + 4, mid - 3), (mid + 3, x1 - 4)):
            x = sx
            while x < ex:
                ln = rng.randint(2, 5)
                for i in range(ln):
                    if x + i < ex:
                        put(a, x + i, yy, 'wood1' if rng.random() > 0.15 else 'wood0')
                x += ln + rng.randint(1, 2)
    for k in range(6):
        put(a, mid + 1, y1 + k - 1, 'red2' if k < 5 else 'red1')         # the ribbon


@rprop('desk_messy', anchor='tl')
def desk_messy():
    """A worn writing desk seen a little from above: a grained top with ink spots, cup rings and scratches,
    the front edge bevelled and chipped; an apron with two drawers (brass ring pulls, a keyhole, one left a
    finger open); square legs and a stretcher. On it: a stack of letters with a wax-sealed one on top, an
    open book with a ribbon, an inkpot with a quill, a brass compass, a magnifier, a little potted plant,
    and sheets hanging over the edge."""
    rng = random.Random(4100)
    W, H = 178, 110
    a = new(W, H)
    tb, tf = 31, 47                                  # top surface back / front edge rows
    # back legs peeking under, front legs, stretcher
    for lx in (8, W - 20):
        K.board(a, lx, tf + 8, 12, H - tf - 9, 'v', base=2, seed=lx * 0.3, bevel=1)
        for yy in range(tf + 8, H - 1):
            put(a, lx + 11, yy, 'wood0')
        for yy in range(H - 6, H - 1):                                 # scuffed feet
            put(a, lx + 1, yy, 'wood4')
    K.board(a, 20, H - 23, W - 40, 5, 'h', base=1, seed=4.4, bevel=1)
    # apron and drawers
    K.board(a, 3, tf + 6, W - 6, 21, 'h', base=3, seed=7.7, bevel=1)
    for (dx, dw, open_) in ((13, 64, False), (W - 77, 64, True)):
        m = K.rect(W, H, dx, tf + 9, dw, 14)
        K.board(a, dx, tf + 9, dw, 14, 'h', base=4 if not open_ else 3, seed=dx * 0.1 + 3, bevel=1, knots=False)
        for x in range(dx - 1, dx + dw + 1):
            put(a, x, tf + 8, 'wood1')
            put(a, x, tf + 23, 'wood5' if not open_ else 'wood1')
        for y in range(tf + 9, tf + 23):
            put(a, dx - 1, y, 'wood1'); put(a, dx + dw, y, 'wood5')
        if open_:                                                      # pulled out a finger: a dark gap above
            for x in range(dx, dx + dw):
                put(a, x, tf + 9, 'ink'); put(a, x, tf + 10, 'wood0')
        # brass ring pull and its back plate
        px_, py_ = dx + dw // 2, tf + 14
        for (ddx, ddy, c) in ((-1, -1, 'gold3'), (0, -1, 'gold2'), (1, -1, 'gold1'), (-1, 0, 'gold2'), (1, 0, 'gold0'),
                              (-2, 2, 'gold3'), (2, 2, 'gold1'), (-2, 3, 'gold2'), (2, 3, 'gold0'), (-1, 4, 'gold2'),
                              (0, 4, 'gold1'), (1, 4, 'gold0'), (0, 0, 'wood0')):
            put(a, px_ + ddx, py_ + ddy, c)
        put(a, px_ + 6, py_ - 1, 'gold1'); put(a, px_ + 6, py_, 'ink')      # keyhole
    # the top: slab front edge then the surface seen from above
    top = K.rect(W, H, 0, tb, W, tf - tb)
    K.wood(a, top, 0, 0, 'h', 4, seed=12.5, ring=3.4)
    for x in range(W):
        put(a, x, tb, 'wood2'); put(a, x, tb + 1, 'wood3')             # far edge
    K.board(a, 0, tf, W, 7, 'h', base=3, seed=2.2, bevel=1, chips=4, rng=rng)
    for x in range(W):
        put(a, x, tf, 'wood5' if x % 31 else 'wood4')                  # the front arris catches the light
    # wear on the top: ink spots, cup rings, scratches
    for (sx, sy) in ((60, 44), (101, 40), (150, 36)):
        put(a, sx, sy, 'ink'); put(a, sx + 1, sy, 'wood0'); put(a, sx, sy + 1, 'wood1')
    for (cx, cy, r) in ((132, 41, 4.0), (40, 43, 3.2)):
        for an in range(0, 360, 12):
            if 200 < an < 300:
                continue
            put(a, cx + r * math.cos(math.radians(an)), cy + r * 0.45 * math.sin(math.radians(an)), 'wood2')
    for _ in range(10):
        sx, sy = rng.randint(4, W - 12), rng.randint(tb + 3, tf - 2)
        for i in range(rng.randint(3, 7)):
            put(a, sx + i, sy - i // 4, 'wood5')
    # a stack of letters, uneven, tied with string, a wax-sealed one on top
    for i in range(9):
        x = 11 + rng.randint(-2, 2) + i // 2
        y = tb + 2 - i * 2
        for xx in range(x, x + 30):
            put(a, xx, y, 'paper4' if i % 2 else 'paper3')
            put(a, xx, y + 1, 'paper3' if i % 2 else 'paper2')
            put(a, xx, y + 2, 'paper1')
        put(a, x, y, 'paper2'); put(a, x + 29, y + 1, 'paper1')
    for yy in range(tb - 14, tb + 5):
        put(a, 26, yy, 'paper1' if yy % 2 else 'paper2')               # the string round the stack
    for xx in range(17, 35):
        for yy in range(tb - 16, tb - 12):
            put(a, xx, yy, 'paper4' if yy < tb - 14 else 'paper3')
    seal = K.ell(W, H, 26, tb - 14, 2.6, 2.2)
    K.dome(a, seal, ['red0', 'red1', 'red2', 'red3', 'red4'], R=2, spec_pow=20, spec_cols=['red5'], spec_thr=0.9)
    put(a, 26, tb - 14, 'red1')
    # the open book
    _book_open(a, 50, tb - 4, 108, tf - 3, rng)
    # inkpot and quill
    ink, im = K.lathe(11, 9, lambda t: 4.6 - (1.4 if t < 0.2 else 0), ['ink', 'gloss0', 'gloss1', 'gloss2', 'stone2'],
                      spec_pow=40, spec_cols=['white'], spec_thr=0.88)
    paste(a, ink, 112, tb + 3)
    put(a, 116, tb + 3, 'ink'); put(a, 117, tb + 3, 'gloss0')
    K.line(a, 118, tb + 3, 128, tb - 19, 'paper4')
    for k in range(11):                                                # the feather: vane both sides of the shaft
        x, y = 123 + k * 0.55, tb - 6 - k * 1.3
        put(a, x - 1, y, 'paper3'); put(a, x - 2, y + 1, 'paper2')
        put(a, x + 1, y, 'paper4'); put(a, x + 2, y - 1, 'paper3' if k % 3 else 'paper2')
    put(a, 129, tb - 20, 'paper3')
    # brass compass, a magnifier
    cm = K.ell(W, H, 141, tf - 6, 6.5, 3.6)
    K.dome(a, cm, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=2.5, spec_pow=20, spec_cols=['white'], spec_thr=0.9)
    face = K.ell(W, H, 141, tf - 6.2, 4.8, 2.4)
    fill(a, face, 'paper3')
    put(a, 142, tf - 7, 'red3'); put(a, 143, tf - 7, 'red2'); put(a, 140, tf - 6, 'stone1'); put(a, 139, tf - 6, 'stone1')
    put(a, 141, tf - 7, 'ink')
    lens = K.ell(W, H, 159, tf - 6, 6.6, 3.2)
    rimm = lens & ~K.ell(W, H, 159, tf - 6, 5.2, 2.2)
    K.dome(a, lens & ~rimm, ['sky1', 'sky2', 'sky3', 'haze3'], R=2)
    fill(a, rimm, 'gold2'); fill(a, rimm & (K.grid(W, H)[1] > tf - 6), 'gold1')
    for (dx, dy) in ((-3, -1), (-2, -2)):
        put(a, 159 + dx, tf - 6 + dy, 'white')
    K.line(a, 165, tf - 4, 172, tf - 1, 'wood1'); K.line(a, 165, tf - 5, 172, tf - 2, 'wood3')
    # the little potted plant at the back corner
    pot = clay_pot(14, 10, seed=9, moss=False)
    rngp = random.Random(4101)
    pl = new(26, 22)
    K.foliage(pl, [(13, 11, 9, 7), (8, 13, 5, 4), (18, 12, 5, 4)], ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'),
              rngp, leaf_len=(3, 4), leaf_w=1.6, spacing=2.5)
    paste(a, pl, W - 28, tb - 24)
    paste(a, pot, W - 22, tb - 6)
    # two letters hanging over the front edge: lit where they lie on the top, in shade where they hang
    for (x, w_, ln, sk) in ((30, 17, 11, 1), (118, 14, 8, -1)):
        for xx in range(x, x + w_):
            put(a, xx, tf - 3, 'paper3'); put(a, xx, tf - 2, 'paper4'); put(a, xx, tf - 1, 'paper4')
            put(a, xx, tf, 'white')
        for yy in range(tf + 1, tf + ln):
            off = ((yy - tf) * sk) // 4
            for xx in range(x + off, x + w_ + off):
                put(a, xx, yy, 'paper2' if xx < x + w_ + off - 2 else 'paper1')
            if yy in (tf + 3, tf + 5, tf + 7) and yy < tf + ln - 1:
                for xx in range(x + 3 + off, x + w_ - 4 + off):
                    if (xx * 5 + yy) % 7:
                        put(a, xx, yy, 'wood2')
        for xx in range(x, x + w_):
            put(a, xx + ((ln - 1) * sk) // 4, tf + ln, 'paper0')
        put(a, x + w_ - 1 + ((ln - 1) * sk) // 4, tf + ln - 1, 'paper1')
    return [K.finish(a)]


@rprop('desk_candle', anchor='bc', fps=10)
def desk_candle():
    """A tallow candle burnt down to a stub on a brass dish: wax drips frozen down its side and pooled in
    the dish, a curled black wick, and a flame that flickers and leans (8 frames)."""
    frames = []
    W, H = 15, 27
    for f in range(F8):
        a = new(W, H)
        dish = K.ell(W, H, 7.5, 23.5, 6.8, 2.2)
        K.dome(a, dish, ['gold0', 'gold1', 'gold2', 'gold3'], R=2, spec_pow=30, spec_cols=['gold4'], spec_thr=0.9)
        for x in range(2, 14):
            put(a, x, 25, 'gold0')
        body, bm = K.lathe(8, 12, lambda t: 3.6, ['paper1', 'paper2', 'paper3', 'paper4', 'white'], seed=4)
        paste(a, body, 4, 11)
        for (x, y0, ln) in ((4, 12, 5), (5, 11, 2), (10, 12, 7), (11, 13, 4)):       # drips
            for k in range(ln):
                put(a, x, y0 + k, 'paper4' if x < 8 else 'paper2')
            put(a, x, y0 + ln, 'paper2' if x < 8 else 'paper1')
        for (x, y) in ((3, 22), (4, 22), (11, 22), (12, 22), (9, 23)):              # wax pooled in the dish
            put(a, x, y, 'paper3')
        for x in range(4, 12):
            put(a, x, 11, 'paper4' if x < 9 else 'paper3')                          # the cupped top
        put(a, 7, 11, 'paper2'); put(a, 8, 11, 'paper2')
        put(a, 8, 10, 'ink'); put(a, 8, 9, 'gloss0'); put(a, 9, 8, 'ink')          # wick
        hgt = [8, 9, 8, 7, 8, 10, 9, 7][f]
        off = [0, 1, 1, 0, -1, -1, 0, 0][f]
        for k in range(hgt):
            t = k / hgt
            x = 8 + off * t * 1.5
            wdt = 1.6 * math.sin(math.pi * min(1, t * 1.4 + 0.15))
            for d in range(int(-wdt), int(wdt) + 1):
                c = 'fire5' if (t < 0.45 and abs(d) < 1) else ('fire4' if t < 0.7 else 'fire3')
                if abs(d) >= 1 and t < 0.3:
                    c = 'fire3'
                put(a, x + d, 9 - k, c)
        put(a, 8, 9, 'sky2')                                            # the blue root of the flame
        frames.append(K.finish(a))
    return frames


# ---------------------------------------------------------------- bookshelf
SPINES = ['red', 'jade', 'gold', 'indigo', 'wood', 'purp', 'teal', 'paper', 'leaf', 'copper']


def book_spine(bw, bh, ramp, rng, title=True, lean=0):
    """A book standing on the shelf, seen by its spine: a rounded spine (lit left), head and tail bands,
    gilt title marks, worn and frayed top."""
    a = new(bw, bh)
    m = np.ones((bh, bw), bool)
    n = K.cyl_normals_v(bw, bh, bw / 2, bw / 2 + 0.6)
    v = K.lambert(n, amb=0.16)
    cols = RAMPS[ramp]
    rp = [f'{ramp}{i}' for i in range(1, min(len(cols), 5))]
    K.paint_v(a, m, v, rp, cuts=[0.3, 0.55, 0.8][:len(rp) - 1])
    gold = 'gold3' if ramp not in ('gold', 'paper') else 'wood1'
    for yy in (3, bh - 4):                                             # bands
        for x in range(bw):
            put(a, x, yy, gold if x < bw - 1 else 'gold1')
    if title:
        for yy in range(7, min(bh - 7, 7 + rng.randint(5, 14)), 2):
            put(a, bw // 2, yy, gold)
            if bw > 6 and rng.random() < 0.5:
                put(a, bw // 2 - 1, yy, gold)
    for x in range(bw):                                                # worn head
        put(a, x, 0, f'{ramp}{min(len(cols) - 1, 4)}' if x < bw // 2 else f'{ramp}2')
    if rng.random() < 0.4:
        put(a, bw - 1, 0, None); put(a, bw - 2, 1, 'paper2')
    return a


@rprop('bookshelf', anchor='tl')
def bookshelf():
    """A tall bookshelf leaning a little: grained carcass, a dark back of planks with gaps; crooked books,
    leaning books, a flat stack; the middle shelf snapped and sagging, propped on a book; on top a jar of
    moss and a plant, scroll tubes and a brass telescope; cobwebs in the corners."""
    rng = random.Random(4300)
    W, H = 92, 181
    a = new(W, H)
    top = 25                                                           # where the case starts (things above)
    ch = H - top - 1
    # carcass sides and back
    back = K.rect(W, H, 6, top + 8, W - 12, ch - 12)
    K.wood(a, back, 0, 0, 'v', 1, seed=33.0, lo=0, hi=2)
    for x in range(6, W - 6, 10):
        for y in range(top + 8, top + ch - 4):
            put(a, x, y, 'ink')                                        # gaps between the back planks
            put(a, x + 1, y, 'wood2' if y % 9 else 'wood1')
    for sx in (1, W - 7):
        K.board(a, sx, top, 6, ch, 'v', base=3 if sx < 10 else 2, seed=sx + 0.5, bevel=1, chips=2, rng=rng)
    K.board(a, 0, top, W, 8, 'h', base=3, seed=1.7, bevel=1)
    for x in range(W):
        put(a, x, top, 'wood5')
    K.board(a, 1, H - 9, W - 2, 8, 'h', base=2, seed=2.9, bevel=1, chips=3, rng=rng)
    shelves = [top + 50, top + 98, top + 146]
    for i, sy in enumerate(shelves):
        if i == 0:                                                     # snapped: two halves sagging to the break
            for x in range(6, W - 6):
                d = 7 - abs(x - 42) * 7 / 36 if x < 42 else 7 - abs(x - 44) * 7 / 40
                d = max(0, d)
                for k in range(5):
                    put(a, x, sy + d + k, ('wood5', 'wood3', 'wood3', 'wood2', 'wood1')[k])
            put(a, 42, sy + 6, 'paper2'); put(a, 43, sy + 7, 'paper3'); put(a, 44, sy + 6, 'paper2')   # splinters
        else:
            K.board(a, 6, sy, W - 12, 5, 'h', base=3, seed=sy * 0.1, bevel=1)
            for x in range(6, W - 6):
                put(a, x, sy + 5, 'wood0')                             # the shadow under the shelf
    # books
    floors = [top + 8, shelves[0], shelves[1], shelves[2]]
    for si in range(3):
        base_y = floors[si + 1] - 1
        if si == 0:
            base_y += 3
        x = 8
        while x < W - 12:
            r = rng.random()
            if r < 0.08:
                x += rng.randint(3, 6)
                continue
            if r < 0.18 and x < W - 32:                                 # a stack lying flat
                for k in range(3):
                    sp = rng.choice(SPINES)
                    bw = 20 - k * 2
                    for yy in range(5):
                        for xx in range(bw):
                            c = f'{sp}{[4, 3, 3, 2, 1][yy]}' if xx < bw - 3 else 'paper3'
                            if xx >= bw - 3:
                                c = ('paper4', 'paper3', 'paper2', 'paper2', 'paper1')[yy]
                            put(a, x + xx + k, base_y - 5 * (k + 1) + 1 + yy, c)
                x += 22
                continue
            bw, bh = rng.randint(5, 9), rng.randint(28, 40)
            bk = book_spine(bw, bh, rng.choice(SPINES), rng)
            if r > 0.86 and x > 14:                                     # leaning on its neighbour
                for yy in range(bh):
                    for xx in range(bw):
                        if bk[yy, xx, 3]:
                            put(a, x + xx - (bh - yy) // 5, base_y - bh + 1 + yy, tuple(bk[yy, xx, :3]))
                x += bw + 2
                continue
            paste(a, bk, x, base_y - bh + 1)
            for yy in range(base_y - bh + 1, base_y + 1):
                put(a, x + bw, yy, 'ink')                               # the dark gap between books
            x += bw + 1
    # on top: jar of moss, plant, scroll tubes, telescope
    jar = new(18, 20)
    jm = K.rect(18, 20, 2, 4, 14, 15)
    K.dome(jar, jm, ['sky0', 'sky1', 'sky2', 'haze2', 'haze3'], R=5, spec_pow=30, spec_cols=['white'], spec_thr=0.86)
    fill(jar, K.rect(18, 20, 3, 11, 12, 7), 'leaf1')
    for x in range(3, 15):
        put(jar, x, 10, 'leaf3' if x % 3 else 'leaf2')
    fill(jar, K.rect(18, 20, 4, 1, 10, 3), 'wood3')
    for x in range(4, 14):
        put(jar, x, 1, 'wood4')
    paste(a, jar, 5, top - 19)
    rngp = random.Random(4301)
    pl = new(30, 24)
    K.foliage(pl, [(15, 13, 11, 8), (8, 15, 6, 5), (22, 14, 6, 5)], ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'),
              rngp, leaf_len=(3, 5), leaf_w=1.6, spacing=2.6)
    paste(a, pl, 0, top - 30)
    for k in range(3):                                                  # scroll tubes, ends showing their roll
        y = top - 5 - k * 5
        x0 = 30 + k * 3
        for x in range(x0, x0 + 30):
            for yy in range(5):
                put(a, x, y + yy, ('paper4', 'paper3', 'paper3', 'paper2', 'paper1')[yy])
        for (dx, dy, c) in ((0, 1, 'paper2'), (0, 2, 'paper0'), (0, 3, 'paper1'), (1, 2, 'paper1')):
            put(a, x0 + 29 + dx, y + dy, c)
        put(a, x0 + 14, y, 'red2'); put(a, x0 + 14, y + 4, 'red1')       # a ribbon tie
    tel = new(30, 9)
    tm = K.rect(30, 9, 1, 2, 27, 5)
    tm[0:2, :] = False
    n = K.cyl_normals_h(30, 9, 4.5, 2.8)
    K.paint_v(tel, tm, K.lambert(n, amb=0.1), ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'],
              spec=K.specular(n, 30), spec_thr=0.86, spec_cols=['white'])
    for x in (9, 18):
        for y in range(2, 7):
            put(tel, x, y, 'gold1')
    paste(a, tel, 58, top - 9)
    # cobwebs
    from shapes import cobweb
    cv = K.as_canvas(a)
    cobweb(cv, 7, top + 9, 14, 'stone3', 'stone2', 'tl')
    cobweb(cv, W - 8, shelves[2] - 2, 11, 'stone3', 'stone2', 'br')
    return [K.finish(a)]


# ---------------------------------------------------------------- wall things
def parchment(w, h, rng, base=2, folds=(2, 2)):
    """Old parchment: torn, fibrous edges, darker toward the edges, fold creases in a grid, stains."""
    a = new(w, h)
    m = np.ones((h, w), bool)
    jag = lambda n: [int(abs(math.sin(i * 1.7 + rng.random()) * 2)) for i in range(n)]
    t, b = jag(w), jag(w)
    l, r = jag(h), jag(h)
    for x in range(w):
        m[:t[x], x] = False
        m[h - b[x]:, x] = False
    for y in range(h):
        m[y, :l[y]] = False
        m[y, w - r[y]:] = False
    d = SH_distance(m)
    X_, Y_ = K.grid(w, h)
    v = 0.62 + 0.25 * np.clip(d / 6.0, 0, 1) - 0.12 * (Y_ / h)
    K.paint_v(a, m, v, ['paper1', 'paper2', 'paper3'], cuts=[0.62, 0.74])
    fx, fy = folds
    for i in range(1, fx):
        x = w * i // fx
        for y in range(h):
            if m[y, x]:
                put(a, x, y, 'paper1'); put(a, x + 1, y, 'paper4' if y % 5 else 'paper3')
    for j in range(1, fy):
        y = h * j // fy
        for x in range(w):
            if m[y, x]:
                put(a, x, y, 'paper1'); put(a, x, y + 1, 'paper4' if x % 5 else 'paper3')
    edge = m & ~K.erode(m)
    fill(a, edge & (K.grid(w, h)[1] < h / 2) & (K.grid(w, h)[0] < w * 0.7), 'paper3')
    fill(a, edge & ((K.grid(w, h)[1] >= h / 2) | (K.grid(w, h)[0] >= w * 0.7)), 'paper1')
    return a, m


def SH_distance(m):
    import shade
    return shade.distance(m)


def pushpin(a, x, y, c):
    r = c[:-1]
    i = int(c[-1])
    put(a, x, y, f'{r}{min(i + 1, len(RAMPS[r]) - 1)}'); put(a, x + 1, y, c)
    put(a, x, y + 1, c); put(a, x + 1, y + 1, f'{r}{max(0, i - 2)}')
    put(a, x - 1, y, c)


@rprop('route_map', anchor='tl')
def route_map():
    """Old route map pinned to the plaster: a folded parchment (creases in a grid), the sea hatched along a
    wavy coast, a river, mountains shaded on their dark sides, forest dots, the dotted red route over the
    pass to an X, a compass rose, runic names, three pins."""
    rng = random.Random(4400)
    W, H = 92, 64
    a, m = parchment(W, H - 2, rng, folds=(3, 2))
    out = new(W, H)
    paste(out, a, 0, 2)
    a = out
    for k in range(70):                                               # the coast and the sea's hatching
        x = 6 + k
        y = 16 + int(9 * math.sin(k * 0.17)) + (k % 4 == 0)
        put(a, x, y, 'water1'); put(a, x, y + 1, 'water2')
        for yy in range(5, y - 1):
            if (x + yy * 2) % 7 == 0 and m[min(H - 3, yy), min(W - 1, x)]:
                put(a, x, yy, 'water2')
    for k in range(18):                                               # a river down from the hills
        put(a, 44 + int(3 * math.sin(k * 0.5)), 26 + k, 'water1')
    for (x, y, s) in ((20, 40, 5), (29, 34, 6), (39, 42, 4), (61, 30, 6), (70, 22, 5), (52, 38, 4)):
        for dy in range(s + 1):
            for dx in range(-dy, dy + 1):
                put(a, x + dx, y - s + dy, 'stone3' if dx < 0 else 'stone1')
        put(a, x, y - s, 'paper4')
        for dx in range(-s, s + 1):
            put(a, x + dx, y + 1, 'paper1')
    for (x, y) in ((50, 49), (57, 47), (53, 45), (60, 50), (63, 46)):
        put(a, x, y, 'leaf1'); put(a, x + 1, y - 1, 'leaf2'); put(a, x, y + 1, 'wood0')
    pts = [(10, 55), (26, 47), (42, 51), (60, 37), (76, 25)]
    k = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(n):
            if (k // 2) % 2 == 0:
                put(a, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 'red2')
            k += 1
    for d in range(-3, 4):
        put(a, 76 + d, 24 + d, 'red3'); put(a, 76 + d, 24 - d, 'red3')
    cx, cy = 81, 50                                                    # compass rose
    for d in range(-7, 8):
        put(a, cx, cy + d, 'wood1' if d > 0 else 'wood2'); put(a, cx + d, cy, 'wood1')
    for d in range(-3, 4):
        put(a, cx + d, cy + d, 'paper1'); put(a, cx + d, cy - d, 'paper1')
    put(a, cx, cy - 8, 'red3'); put(a, cx, cy - 7, 'red2')
    rune(a, cx - 1, cy - 14, 'N', 'red2')
    runes_h(a, 8, 7, 'SEA', 'water0')
    runes_h(a, 24, 56, 'PASS', 'wood1')
    runes_h(a, 60, 13, 'TEA', 'red1')
    for (sx, sy, r) in ((66, 54, 4), (20, 10, 3)):                    # tea stains
        for an in range(0, 360, 15):
            put(a, sx + r * math.cos(math.radians(an)), sy + r * 0.8 * math.sin(math.radians(an)), 'paper1')
    for (x, c) in ((5, 'red3'), (W - 7, 'jade3'), (W // 2, 'gold3')):
        pushpin(a, x, 2, c)
    return [K.finish(a)]


@rprop('sketch_pinned', anchor='tl')
def sketch_pinned():
    """A charcoal sketch of a tree on a scrap of paper, smudged, pinned with a brass pin."""
    rng = random.Random(4410)
    W, H = 24, 33
    a, m = parchment(W, H - 2, rng, folds=(1, 1))
    for y in range(a.shape[0]):
        for x in range(W):
            if a[y, x, 3]:
                c = tuple(a[y, x, :3])
                if c == K.rgb('paper2'):
                    a[y, x, :3] = K.rgb('paper3')
    out = new(W, H)
    paste(out, a, 0, 2)
    a = out
    for y in range(18, 29):                                           # the trunk, two charcoal strokes
        put(a, 12 + (y > 25), y, 'stone0'); put(a, 13 + (y > 25), y, 'stone1')
    put(a, 10, 28, 'stone1'); put(a, 15, 28, 'stone1')
    crown = K.ell(W, H, 12.5, 13, 8, 6.5) | K.ell(W, H, 8, 15, 4, 3.5) | K.ell(W, H, 17, 14.5, 4, 3.5)
    X, Y = K.grid(W, H)
    fill(a, crown, 'stone3')
    shade_ = crown & ((X - 12.5) + (Y - 13) * 1.2 > 1)
    fill(a, shade_ & (((X - Y) % 2) < 1), 'stone2')                    # hatched shade side
    fill(a, shade_ & ((X - 12.5) + (Y - 13) * 1.2 > 6) & (((X - Y) % 3) < 1), 'stone0')
    fill(a, crown & ~K.erode(crown) & (((X * 3 + Y) % 4) != 0), 'stone1')
    for (x, y) in ((9, 11), (10, 10), (14, 9), (15, 10)):
        put(a, x, y, 'paper4')                                           # rubbed-out highlights
    for k in range(6):
        put(a, 4 + k, 30, 'stone3')                                    # a thumb smudge
    pushpin(a, 12, 2, 'gold3')
    return [K.finish(a)]


@rprop('red_lantern', anchor='none', shadow='drop_far')
def red_lantern():
    return [lantern(2022, False, f) for f in range(F8)]


@rprop('walking_staff', anchor='tl')
def walking_staff():
    """A knotted walking staff leaning on the wall: gnarled wood with bark ridges and knots, the grip wrapped
    in a worn strip of cloth, a brass bell on a red cord and a paper omamori charm, an iron ferrule."""
    W, H = 16, 142
    a = new(W, H)
    pts = [(9, 6), (8.5, 30), (9.5, 52), (8.5, 80), (9.2, 108), (8.2, 138)]
    m, smp = K.capsule(W, H, pts, 2.4, 1.9, n=12)
    knob = K.ell(W, H, 9, 6, 4.2, 4.6)
    m |= knob
    for ky in (31, 64, 97, 120):                                       # knots
        m |= K.ell(W, H, 9 + (1 if ky % 2 else -1) * 1.6, ky, 2.2, 2.6)
    n = K.dome_normals(m, R=2.4, blur=1)
    v = K.lambert(n, amb=0.12)
    Y = np.arange(H)[:, None] * np.ones((1, W))
    v = v - 0.12 * (np.sin(Y * 0.9) > 0.6)                            # bark ridges
    K.paint_v(a, m, v, ['bark0', 'bark1', 'bark2', 'bark3', 'bark4'], cuts=[0.25, 0.45, 0.65, 0.85])
    for ky in (31, 64, 97, 120):
        put(a, 9 + (1 if ky % 2 else -1) * 1.6, ky, 'bark0')
    for y in range(18, 30):                                            # cloth grip
        for x in range(6, 12):
            if m[y, x]:
                put(a, x, y, ('paper3', 'paper2', 'paper2', 'paper1')[min(3, (x - 6) // 2 + ((y + x) % 3 == 0))])
        if y % 3 == 0:
            for x in range(6, 12):
                if m[y, x]:
                    put(a, x, y, 'paper0')
    put(a, 12, 29, 'paper1'); put(a, 13, 31, 'paper1')                 # a loose end
    for y in range(9, 21):
        put(a, 12 + (y > 15), y, 'red2' if y % 2 else 'red1')          # the bell's cord
    bell = K.ell(W, H, 13, 23, 2.6, 2.6)
    K.dome(a, bell, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=2, spec_pow=20, spec_cols=['white'], spec_thr=0.9)
    put(a, 13, 25, 'gold0')
    for y in range(31, 41):                                            # the omamori charm
        for x in range(2, 7):
            put(a, x, y, 'paper4' if x < 6 else 'paper2')
    rune(a, 3, 33, 'K', 'red2')
    put(a, 4, 31, 'red2'); put(a, 5, 30, 'red2'); put(a, 6, 29, 'red2'); put(a, 7, 28, 'red1')
    for y in range(H - 5, H - 1):                                      # iron ferrule
        for x in range(6, 11):
            if m[y, x]:
                put(a, x, y, 'stone3' if x < 8 else 'stone1')
    return [K.finish(a)]


# ---------------------------------------------------------------- floor things
@rprop('book_pile', anchor='bc')
def book_pile():
    """A pile of five books on the floor, each seen by its spine and its cover top (we look down on them):
    cloth covers with gilt bands, the page block's edge, frayed corners, one bookmark."""
    rng = random.Random(4600)
    W, H = 44, 33
    a = new(W, H)
    y = 27
    for k in range(5):
        bw = rng.randint(28, 38)
        x = rng.randint(1, 43 - bw)
        sp = rng.choice(['red', 'jade', 'indigo', 'gold', 'purp', 'teal'])
        th = 6 if k != 2 else 5
        for yy in range(th):                                           # the spine face
            for xx in range(bw):
                c = f'{sp}{[3, 2, 2, 2, 1, 0][min(5, yy)]}'
                if xx in (2, bw - 3):
                    c = 'gold2' if yy < th - 1 else 'gold1'
                put(a, x + xx, y + yy, c)
        for xx in range(bw):
            put(a, x + xx, y - 1, f'{sp}4')                            # the cover's top edge, lit
        for yy in range(1, th - 1):
            put(a, x + bw - 1, y + yy, 'paper3' if yy % 2 else 'paper2')   # the page block at the end
        put(a, x, y, f'{sp}4'); put(a, x + bw - 1, y + th - 1, 'paper1')
        if k == 3:
            for yy in range(th + 3):
                put(a, x + 8, y - 1 + yy, 'red3' if yy < th + 2 else 'red2')   # bookmark ribbon
        y -= th
    return [K.finish(a)]


@rprop('papers_scattered', anchor='none', shadow='none')
def papers_scattered():
    """Letters and sketches scattered on the floor, in perspective: curled corners, folds, lines of script,
    one sketch of a mountain, a footprint across one."""
    rng = random.Random(4610)
    W, H = 88, 20
    a = new(W, H)
    sheets = [(1, 7, 24, 'paper4'), (21, 1, 22, 'paper3'), (49, 8, 26, 'paper4'), (39, 11, 16, 'paper3'),
              (67, 3, 18, 'paper4')]
    for i, (x, y, w_, c) in enumerate(sheets):
        m = K.poly(W, H, [(x, y + 7), (x + 4, y), (x + w_, y + 1), (x + w_ - 3, y + 8)])
        fill(a, m, c)
        fill(a, m & ~K.shift(m, 0, 1), K.step(c, 1) if c != 'paper4' else 'white')
        fill(a, m & ~K.shift(m, 0, -1), 'paper1')
        if i != 3:
            for yy in range(y + 3, y + 7, 2):
                for xx in range(x + 5 + (yy - y) // 3, x + w_ - 5):
                    if rng.random() < 0.7 and m[min(H - 1, yy), min(W - 1, xx)]:
                        put(a, xx, yy, 'wood1')
        else:
            for d in range(5):
                put(a, x + 4 + d, y + 6 - d, 'stone1'); put(a, x + 13 - d, y + 6 - d, 'stone1')
        put(a, x + w_ - 3, y + 1, 'paper2'); put(a, x + w_ - 2, y + 2, 'paper1')       # curled corner
    for (dx, dy) in ((52, 12), (54, 11), (56, 12), (55, 13), (58, 12)):               # a dusty footprint
        put(a, dx, dy, 'paper2')
    return [K.finish(a)]


@rprop('ficus_plant', anchor='bc')
def ficus_plant():
    """A tall leafy plant (a weeping fig) in a cracked indigo glazed pot: three stems, glossy leaf clumps lit
    from the window, a few yellowed leaves, the pot mended with a wire round its crack, moss on the soil."""
    rng = random.Random(4700)
    W, H = 72, 128
    a = new(W, H)
    bark_limb(a, [(36, 104), (33, 78), (39, 50), (35, 24)], 2.6, 1.0, ramp=('wood0', 'wood1', 'wood2', 'wood3', 'wood4'))
    bark_limb(a, [(35, 80), (21, 60), (15, 46)], 1.5, 0.7, ramp=('wood0', 'wood1', 'wood2', 'wood3', 'wood4'))
    bark_limb(a, [(38, 64), (53, 48), (57, 36)], 1.5, 0.7, ramp=('wood0', 'wood1', 'wood2', 'wood3', 'wood4'))
    G = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')
    for lobes in ([(36, 56, 13, 9), (28, 72, 9, 7)], [(16, 44, 13, 10), (10, 52, 7, 6)], [(57, 36, 12, 10), (62, 46, 7, 6)],
                  [(35, 20, 16, 13), (26, 26, 8, 7), (46, 24, 8, 7)]):
        K.foliage(a, lobes, G, rng, leaf_len=(4, 6), leaf_w=2.0, spacing=3.2, under=0.4,
                  cuts=[0.24, 0.38, 0.52, 0.66, 0.82])
    for (x, y) in ((24, 76), (62, 52)):                                 # yellowed leaves
        leaf(a, x, y, 1.9, 4, 1.4, ('wood1', 'wood2', 'gold1', 'gold2'), vein=False)
    pot, pm = K.lathe(38, 24, lambda t: 18.5 * (1 - t * 0.25), ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4'],
                      spec_pow=40, spec_cols=['white'], spec_thr=0.88, seed=3)
    paste(a, pot, 17, H - 25)
    for x in range(18, 54):
        put(a, x, H - 25, 'indigo4' if x < 40 else 'indigo3')
        put(a, x, H - 24, 'wood1')
        if (x * 3) % 7 < 2:
            put(a, x, H - 24, 'leaf2')
    x = 31
    for y in range(H - 22, H - 3):                                      # the crack, and the wire that mends it
        put(a, x, y, 'indigo0')
        put(a, x + 1, y, 'indigo3')
        if y % 3 == 0:
            x += 1
    for xx in range(18, 54):
        put(a, xx, H - 14, 'stone2' if xx < 40 else 'stone1')
    put(a, 33, H - 15, 'stone3'); put(a, 34, H - 13, 'stone0')
    return [K.finish(a)]


# ---------------------------------------------------------------- wall shelf
@rprop('wall_shelf', anchor='tl')
def wall_shelf():
    """A plank shelf on carved brackets: folded linen (indigo, cream, rust), a clay tokkuri, a small box with a
    brass clasp, a candle stub on a dish with its drips, a rolled map tied with red cord, dried lavender in
    a cup; dust along the plank, a nail."""
    rng = random.Random(96)
    W, H = 152, 40
    a = new(W, H)
    top = 26
    K.board(a, 1, top, W - 2, 5, 'h', base=3, seed=9.6, bevel=1, chips=3, rng=rng)
    for x in range(1, W - 1):
        put(a, x, top, 'wood5' if x % 17 else 'wood4')
    for bx in (15, W - 23):                                             # carved brackets with a scroll
        m = K.poly(W, H, [(bx, top + 5), (bx + 8, top + 5), (bx + 8, top + 8), (bx + 4, top + 13), (bx, top + 13)])
        m &= ~K.ell(W, H, bx + 7.5, top + 11, 2.2, 2.2)
        K.dome(a, m, ['wood0', 'wood1', 'wood2', 'wood3', 'wood4'], R=2)
        K.nail(a, bx + 2, top + 10)
    # folded linen: three cloths stacked, each with its fold and a slack edge
    for k, (rp, hh) in enumerate(((K.R('indigo'), 6), (['paper1', 'paper2', 'paper3', 'paper4', 'white'], 5),
                                  (['red0', 'copper1', 'copper2', 'copper3', 'copper4'], 6))):
        y0 = top - 6 * (k + 1) + (1 if k == 1 else 0)
        m = K.rect(W, H, 3 + k, y0, 29, hh)
        m[y0, 3 + k] = m[y0, 31 + k] = m[y0 + hh - 1, 3 + k] = False
        K.dome(a, m, rp, R=3, profile='flat', amb=0.25)
        for x in range(4 + k, 31 + k):
            put(a, x, y0 + hh // 2, rp[1])
            put(a, x, y0 + hh // 2 - 1, rp[3])
        for yy in range(y0, y0 + hh):
            put(a, 31 + k, yy, rp[1])
    # tokkuri
    prof = lambda t: 1.6 if t < 0.25 else 1.6 + 4.4 * math.sin(math.pi * min(1, (t - 0.2) / 0.85))
    b, bm = K.lathe(12, 22, prof, ['red0', 'copper1', 'copper2', 'copper3', 'paper2'], spec_pow=40,
                    spec_cols=['paper4'], spec_thr=0.88, seed=2)
    paste(a, b, 40, top - 22)
    put(a, 46, top - 22, 'wood1')
    for x in range(42, 50):
        if b[12, x - 40, 3]:
            put(a, x, top - 10, 'paper2' if x < 47 else 'paper1')       # a glaze band
    # the box
    K.board(a, 58, top - 9, 19, 9, 'h', base=2, seed=4.1, bevel=1)
    K.board(a, 57, top - 12, 21, 3, 'h', base=3, seed=5.2, bevel=1)
    put(a, 67, top - 9, 'gold4'); put(a, 68, top - 9, 'gold2'); put(a, 67, top - 8, 'gold2'); put(a, 68, top - 8, 'gold0')
    # candle stub on a dish
    dish = K.ell(W, H, 88, top - 1, 5.5, 1.6)
    K.dome(a, dish, ['stone1', 'stone2', 'stone3', 'stone4'], R=1.5)
    for y in range(top - 8, top - 1):
        put(a, 86, y, 'paper4'); put(a, 87, y, 'paper3'); put(a, 88, y, 'paper3'); put(a, 89, y, 'paper2')
    for (x, y) in ((86, top - 5), (85, top - 2), (89, top - 4), (90, top - 2)):
        put(a, x, y, 'paper3')
    put(a, 87, top - 9, 'ink'); put(a, 88, top - 10, 'ink')
    # rolled map, tied
    for x in range(96, 125):
        for y in range(top - 6, top):
            t = (y - (top - 6)) / 5.0
            put(a, x, y, ['paper1', 'paper2', 'paper3', 'paper4', 'white'][min(4, int((0.3 + 0.7 * math.sin(math.pi * t)) * 4))])
    for (dx, dy, c) in ((0, -5, 'paper2'), (0, -4, 'paper1'), (1, -3, 'paper0'), (0, -2, 'paper1'), (-1, -3, 'paper2'),
                        (0, -1, 'paper2')):
        put(a, 125 + dx, top + dy, c)
    for y in range(top - 6, top):
        put(a, 108, y, 'red2'); put(a, 109, y, 'red1')
    put(a, 110, top - 1, 'red2'); put(a, 111, top, 'red1')
    # lavender in a cup
    cup, cm = K.lathe(10, 9, lambda t: 3.6 + 0.8 * t, ['jade0', 'jade1', 'jade2', 'jade3', 'jade4'], spec_pow=30,
                      spec_cols=['white'], spec_thr=0.9)
    for k in range(9):
        an = math.radians(-60 + k * 15)
        ln = rng.randint(10, 15)
        for t in range(ln):
            x = 137 + math.sin(an) * t * 0.6
            y = top - 9 - t
            c = 'leaf1' if t < ln - 4 else ('purp3' if (t + k) % 2 else 'purp2')
            put(a, x, y, c)
            if t >= ln - 4 and t % 2 == 0:
                put(a, x + 1, y, 'purp1')
    paste(a, cup, 132, top - 9)
    for x in range(36, 140, 11):
        put(a, x, top - 1, 'paper1') if not a[top - 1, x, 3] else None    # dust
    return [K.finish(a)]


# ---------------------------------------------------------------- mirror
@rprop('bronze_mirror', anchor='tl')
def bronze_mirror():
    """A round bronze mirror on a red cord from a nail: a cast rim with a beaded ring, green patina in its
    hollows, the polished face showing the dim room and the window as a pale patch, a red tassel."""
    W, H = 30, 51
    a = new(W, H)
    put(a, 15, 0, 'stone3'); put(a, 16, 0, 'stone1')
    K.line(a, 15, 1, 7, 12, 'red2'); K.line(a, 16, 1, 24, 12, 'red1')
    X, Y = K.grid(W, H)
    cx, cy = 15.5, 26
    rim = K.ell(W, H, cx, cy, 14, 14)
    K.dome(a, rim, ['copper0', 'copper1', 'gold1', 'gold2', 'gold3'], R=3, spec_pow=30, spec_cols=['gold4'], spec_thr=0.9)
    rr = np.hypot(X - cx, Y - cy)
    beads = rim & (np.abs(rr - 12.6) < 0.7) & ((np.round(np.arctan2(Y - cy, X - cx) * 7) % 2) == 0)
    fill(a, beads, 'gold3')
    pat = rim & (np.abs(rr - 13.3) < 0.8) & ((X - cx) - (Y - cy) > 4)
    fill(a, pat & (((X + Y) % 3) != 0), 'jade2')
    face = K.ell(W, H, cx, cy, 11.2, 11.2)
    d = np.hypot(X - 10, Y - 20) / 18.0
    v = 0.85 - 0.6 * d + 0.05 * np.sin(X * 0.7 + Y * 0.3)
    K.paint_v(a, face, v, ['copper1', 'gold1', 'gold2', 'gold3'], cuts=[0.24, 0.42, 0.62])
    win = face & (X > 7) & (X < 13) & (Y > 18) & (Y < 25)
    fill(a, win, 'haze3')
    fill(a, win & ((np.abs(X - 10) < 0.6) | (np.abs(Y - 21) < 0.6)), 'gold1')
    put(a, 8, 17, 'white'); put(a, 9, 17, 'paper4')
    for y in range(37, 41):
        put(a, 15, y, 'red2'); put(a, 16, y, 'red1')
    put(a, 15, 41, 'gold3'); put(a, 16, 41, 'gold1')
    for x in range(13, 19):
        for y in range(42, 49 + (x % 2)):
            put(a, x, y, 'red3' if x < 15 else ('red2' if x < 17 else 'red1'))
    return [K.finish(a)]


# ---------------------------------------------------------------- pegs, rope, satchel
@rprop('pegs_rope_satchel', anchor='tl')
def pegs_rope_satchel():
    """A peg rail with turned pegs: a coil of hemp rope hanging from the first, the strands twisting round
    the coil, its end whipped with twine; a leather satchel hanging by its strap from the second, the flap
    stitched, a brass buckle, scuffed corners, a darker patch where hands hold it."""
    W, H = 76, 52
    a = new(W, H)
    K.board(a, 0, 2, W, 5, 'h', base=2, seed=6.6, bevel=1)
    for x in range(W):
        put(a, x, 2, 'wood4')
    for px_ in (12, 46):
        pm = K.ell(W, H, px_ + 2, 6.5, 2.6, 2.6)
        K.dome(a, pm, ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], R=2)
    K.nail(a, 2, 4); K.nail(a, W - 4, 4)
    # rope coil: loops of twisted strands
    for k in range(5):
        r = 10 - k * 0.8
        for an in range(0, 360, 2):
            ra = math.radians(an)
            x = 14 + math.cos(ra) * r * 0.75
            y = 20 + math.sin(ra) * r + k * 0.6
            tw = (an // 10 + k) % 2
            c = ('paper3', 'paper2') if tw else ('gold1', 'paper1')
            put(a, x, y, c[0] if math.sin(ra) < 0.3 else c[1])
    for k in range(14):                                                 # the loose end, whipped
        x, y = 13 - k * 0.15, 30 + k
        put(a, x, y, 'paper2' if k % 2 else 'gold1'); put(a, x - 1, y, 'paper1')
    for y in (40, 41):
        put(a, 11, y, 'red1'); put(a, 12, y, 'red2')
    # satchel
    K.line(a, 48, 8, 38, 22, 'wood1'); K.line(a, 49, 8, 39, 22, 'copper1')
    K.line(a, 48, 8, 60, 22, 'wood1'); K.line(a, 49, 8, 61, 22, 'wood0')
    LE = ['wood0', 'wood1', 'copper1', 'copper2', 'copper3']
    sm = K.poly(W, H, [(36, 22), (62, 22), (64, 44), (60, 50), (38, 50), (34, 44)])
    K.dome(a, sm, LE, R=6, amb=0.2, spec_pow=30, spec_cols=['copper4'], spec_thr=0.9)
    fm = K.poly(W, H, [(35, 22), (63, 22), (62, 34), (49, 37), (36, 34)])
    K.dome(a, fm, ['ink', 'wood0', 'wood1', 'wood2', 'copper2'], R=4, amb=0.25)
    fl = fm & ~K.erode(fm)
    for (y, x) in zip(*np.nonzero(K.erode(fm) & ~K.erode(fm, 2))):
        if (x + y) % 3 == 0:
            put(a, x, y, 'copper3')                                     # stitching round the flap
    for x in range(45, 52):
        put(a, x, 32, 'gold3' if x < 49 else 'gold1'); put(a, x, 36, 'gold1')
    for y in range(32, 37):
        put(a, 45, y, 'gold3'); put(a, 51, y, 'gold1')
    for y in range(33, 36):
        put(a, 48, y, 'stone3')
    for (x, y) in ((37, 48), (38, 49), (61, 48), (62, 47)):
        put(a, x, y, 'copper3')                                         # scuffed corners
    for y in range(39, 46):                                             # darkened where hands hold it
        for x in range(55 - (y > 42), 60):
            if sm[y, x]:
                K.tone(a, x, y, -1)
    return [K.finish(a)]


# ---------------------------------------------------------------- herbs
@rprop('herb_bundle', anchor='tl')
def herb_bundle():
    """Dried herbs hanging head-down from a nail, tied with string: stalks of sage and thyme gone grey-green,
    lavender heads and yellow tansy buttons at the tips, a few leaves dropped curling."""
    rng = random.Random(70)
    W, H = 19, 44
    a = new(W, H)
    put(a, 9, 0, 'stone3'); put(a, 10, 0, 'stone1')
    for y in range(1, 5):
        put(a, 9, y, 'paper2' if y % 2 else 'paper1')
    stalks = []
    for k in range(17):
        an = rng.uniform(-0.42, 0.42)
        ln = rng.randint(22, 36)
        stalks.append((an, ln, k))
    for (an, ln, k) in sorted(stalks, key=lambda s: -abs(s[0])):
        for t in range(ln):
            x = 9.5 + math.sin(an) * t * 0.7
            y = 7 + t
            if y >= H - 1:
                break
            c = 'wood2' if t < 5 else ('leaf2' if (t + k) % 3 else 'leaf1')
            if t > ln - 6:
                c = ('purp2', 'purp3') if k % 3 == 0 else (('gold2', 'gold3') if k % 3 == 1 else ('leaf3', 'leaf2'))
                c = c[t % 2]
            put(a, x, y, c)
            if 8 < t < ln - 6 and (t + k) % 4 == 0:
                put(a, x + (1 if an > 0 else -1), y + 1, 'leaf0')            # a dry leaf
    for x in range(7, 13):
        put(a, x, 5, 'paper3'); put(a, x, 6, 'red2' if x % 2 else 'red1')
    put(a, 6, 7, 'paper2'); put(a, 13, 7, 'paper1')
    return [K.finish(a)]
