"""Remade room-3 wall props: the corkboard and its notes, the hanging scroll, the
glazed cabinet, the teaware shelf and what stands on it.

Same sizes as the pack. Hung things get a drop shadow on the wall, shelf things a
contact shadow (baked by remake_props_room3.place)."""
import math
import random
import numpy as np
from pixel import Canvas, PAL
import woodgrain as WG
import remake_props_room3_kit as K
from remake_props_room3 import remake


# ---------------------------------------------------------------- corkboard
NOTE_SPOTS = [(10, 6, 18, 40), (50, 8, 34, 40), (100, 6, 28, 46), (148, 8, 38, 30), (196, 10, 28, 34),
              (26, 68, 30, 40), (114, 70, 14, 48), (178, 66, 36, 30)]      # where the notes hung (board coords)


def grain_lines(cv, sel, along, rng, c='wood3', every=3, seg=(6, 22), gap=(2, 9), amp=0.7, period=17.0, light=None):
    """Hand-drawn grain on a flat face: long wavering 1 px lines along the board,
    broken into strokes, with now and then a lighter streak beside one."""
    H, W = sel.shape
    ys, xs = np.nonzero(sel)
    if not len(ys):
        return
    if along == 'h':
        lo, hi, a0, a1 = ys.min(), ys.max(), xs.min(), xs.max()
    else:
        lo, hi, a0, a1 = xs.min(), xs.max(), ys.min(), ys.max()
    for k, base in enumerate(range(lo + rng.randint(0, every - 1), hi + 1, every)):
        ph = rng.uniform(0, 6.3)
        t = a0 + rng.randint(0, 6)
        while t <= a1:
            ln = rng.randint(*seg)
            for s in range(t, min(a1 + 1, t + ln)):
                off = int(round(amp * math.sin(s / period + ph)))
                x, y = (s, base + off) if along == 'h' else (base + off, s)
                if 0 <= x < W and 0 <= y < H and sel[y, x]:
                    cv.px(x, y, c)
                    if light and (s - t) % 5 == 2:
                        x2, y2 = (x, y - 1) if along == 'h' else (x - 1, y)
                        if 0 <= x2 < W and 0 <= y2 < H and sel[y2, x2]:
                            cv.px(x2, y2, light)
            t += ln + rng.randint(*gap)


def _frame(cv, x0, y0, x1, y1, fw, rng):
    """A bevelled wooden frame with mitred corners: every member has the same flat face
    with grain along it; the bevels are lit or shaded by the way they face; the joints
    show, one has opened, nails pin the corners."""
    H, W = cv.a.shape[:2]
    yy, xx = K.grid(H, W)
    inside = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    hole = (xx >= x0 + fw) & (xx <= x1 - fw) & (yy >= y0 + fw) & (yy <= y1 - fw)
    fr = inside & ~hole
    dl, dr, dt, db = xx - x0, x1 - xx, yy - y0, y1 - yy
    dmin = np.minimum(np.minimum(dl, dr), np.minimum(dt, db))
    member = np.where(dt == dmin, 0, np.where(db == dmin, 1, np.where(dl == dmin, 2, 3)))     # top, bottom, left, right
    # profile from the outer edge in: rounded outer edge, the flat face, the inner bevel, the lip
    prof = {0: ['wood4', 'wood3', 'wood3', 'wood3', 'wood2', 'wood1', 'wood0'],
            2: ['wood4', 'wood3', 'wood3', 'wood3', 'wood2', 'wood1', 'wood0'],
            1: ['wood1', 'wood2', 'wood3', 'wood3', 'wood3', 'wood4', 'wood2'],
            3: ['wood1', 'wood2', 'wood3', 'wood3', 'wood3', 'wood4', 'wood2']}
    for k in range(4):
        for i, c in enumerate(prof[k]):
            K.put(cv, fr & (member == k) & (dmin == i), c)
    face = fr & (dmin >= 1) & (dmin <= 3)
    for k, along in ((0, 'h'), (1, 'h'), (2, 'v'), (3, 'v')):
        grain_lines(cv, face & (member == k), along, rng, 'wood2', every=2, seg=(5, 26), gap=(3, 12),
                    light='wood4' if k in (0, 2) else None)
    # a knot on the top member and the right member
    for (kx, ky) in ((70, y0 + 3), (x1 - 3, 40)):
        cv.px(kx, ky, 'wood1'); cv.px(kx + 1, ky, 'wood0'); cv.px(kx - 1, ky, 'wood2'); cv.px(kx + 2, ky, 'wood2')
    # mitre seams on the corner diagonals; the bottom-right joint has opened
    for (cx_, cy_, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        for k in range(1, fw - 1):
            cv.px(cx_ + sx * k, cy_ + sy * k, 'wood1')
    for k in range(1, fw):
        cv.px(x1 - k, y1 - k, 'wood0'); cv.px(x1 - k - 1, y1 - k, 'wood0')
    for (nx, ny) in ((x0 + 3, y0 + 4), (x1 - 4, y0 + 3), (x0 + 4, y1 - 3), (x1 - 3, y1 - 4)):
        cv.px(nx, ny, 'stone1'); cv.px(nx - 1, ny - 1, 'stone3'); cv.px(nx + 1, ny + 1, 'wood2')
    return fr


def corkboard_art():
    """An empty old corkboard: cork in clustered granules, the frame casting a
    shadow onto it, paler squares and pin holes where notes used to hang, a torn
    corner still pinned, a stray pushpin, chips and a crack in the frame, an empty
    brass hook, a cobweb, and moss creeping in from the bottom corners."""
    rng = random.Random(3001)
    W, H = 246, 136
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    x0, y0, x1, y1, fw = 1, 1, W - 2, H - 2, 7
    cork = (xx >= x0 + fw) & (xx <= x1 - fw) & (yy >= y0 + fw) & (yy <= y1 - fw)
    # cork: a base tone, a few soft lighter drifts, then granules in clusters
    n1 = WG.noise2(xx / 14.0, yy / 9.0, 3.0) * 0.7 + WG.noise2(xx / 5.0, yy / 4.0, 7.0) * 0.3
    K.put(cv, cork, 'wood4')
    dens = 0.62 + 0.4 * (n1 - 0.5)
    for gy in range(y0 + fw, y1 - fw + 1, 2):
        for gx in range(x0 + fw + (gy % 4) // 2 * 2, x1 - fw + 1, 4):
            x = gx + rng.randint(0, 1)
            y = gy
            if not cork[y, x] or rng.random() > dens[y, x]:
                continue
            kind = rng.random()
            pts = [(x, y), (x + 1, y)] if rng.random() < 0.7 else [(x, y), (x, y + 1)]
            if rng.random() < 0.2:
                pts.append((x + 1, y + 1))
            c = 'wood5' if kind < 0.4 else ('gold1' if kind < 0.55 else ('wood3' if kind < 0.93 else 'wood6'))
            for (px_, py_) in pts:
                if 0 <= px_ < W and 0 <= py_ < H and cork[py_, px_]:
                    cv.px(px_, py_, c)
    for _ in range(40):                                                   # deeper pits in the cork
        x, y = rng.randint(x0 + fw + 1, x1 - fw - 2), rng.randint(y0 + fw + 1, y1 - fw - 2)
        cv.px(x, y, 'wood2'); cv.px(x + 1, y, 'wood3'); cv.px(x, y + 1, 'wood3')
    # pale squares where the notes hung (the cork round them has darkened), pin holes at their tops
    for (nx, ny, nw, nh) in NOTE_SPOTS:
        sq = (xx >= x0 + nx) & (xx < x0 + nx + nw) & (yy >= y0 + ny + 2) & (yy < y0 + ny + nh) & cork
        dark_g = sq & np.all(cv.a[..., :3] == np.array(PAL['wood3'], np.uint8), axis=-1)
        K.put(cv, dark_g, 'wood4')                                            # kept clean under the paper
        K.put(cv, sq & ~K.sh(sq, 0, 1) & ~K.sh(sq, 1, 0) | (sq & ~K.sh(sq, 0, 1)), 'wood5')   # a faint pale rim
        dust = (K.sh(sq, 1, 0) | K.sh(sq, 0, 1)) & ~sq & cork
        K.put(cv, dust & ~K.sh(sq, 0, 1) | (dust & ~K.sh(sq, 1, 0)), 'wood3')     # grime gathered round its edge
        hx, hy = x0 + nx + nw // 2, y0 + ny + 2
        for (dx, dy) in ((0, 0), (3, 1), (-2, 2)):
            if cork[hy + dy, hx + dx]:
                cv.px(hx + dx, hy + dy, 'wood1'); cv.px(hx + dx + 1, hy + dy + 1, 'wood5')
    # more pin holes scattered where things were pinned and moved
    for _ in range(34):
        x, y = rng.randint(x0 + fw + 2, x1 - fw - 3), rng.randint(y0 + fw + 2, y1 - fw - 3)
        cv.px(x, y, 'wood1'); cv.px(x + 1, y + 1, 'wood5')
    # the frame casts its shadow onto the cork (top and left), the cork darkens into the corners
    shade1 = cork & ((yy <= y0 + fw + 1) | (xx <= x0 + fw + 1))
    shade2 = cork & ((yy == y0 + fw) | (xx == x0 + fw))
    K.shift(cv, shade1, -1)
    K.shift(cv, shade2, -1)
    fr = _frame(cv, x0, y0, x1, y1, fw, rng)
    # wear on the frame: chips to the bare pale wood, a crack along the bottom member, scuffs
    for (cx_, cy_, w_, h_) in ((92, y1 - 5, 7, 3), (160, y0 + 2, 5, 2), (x0 + 2, 60, 2, 6), (x1 - 3, 96, 2, 4)):
        for y in range(cy_, cy_ + h_):
            for x in range(cx_, cx_ + w_):
                if fr[y, x]:
                    cv.px(x, y, 'wood6' if (y == cy_ or x == cx_) else 'wood5')
        for x in range(cx_, cx_ + w_):
            if fr[cy_ + h_, x]:
                cv.px(x, cy_ + h_, 'wood2')
    for x in range(120, 152):
        cv.px(x, y1 - 3 + (1 if 132 < x < 141 else 0), 'wood1')
    # an empty brass hook on the top member
    hx = W // 2
    for (x, y, c) in ((hx - 1, y0 + 2, 'gold3'), (hx, y0 + 2, 'gold4'), (hx + 1, y0 + 2, 'gold2'), (hx, y0 + 3, 'gold1'),
                      (hx - 2, y0 + 1, 'gold2'), (hx + 2, y0 + 1, 'gold1'), (hx - 2, y0, 'gold3'), (hx + 2, y0, 'gold2')):
        cv.px(x, y, c)
    # a torn corner of an old note, still pinned; a stray pushpin; a brass tack
    tri = K.poly(H, W, [(x0 + 104, y0 + 72), (x0 + 112, y0 + 72), (x0 + 104, y0 + 81)])
    K.put(cv, tri & cork, 'paper3'); K.put(cv, tri & cork & ~K.sh(tri, -1, -1), 'paper1')
    K.put(cv, K.sh(tri, 1, 1) & ~tri & cork, 'wood2')
    for (px_, py_, c) in ((x0 + 107, y0 + 74, 'jade3'), (x0 + 202, y0 + 104, 'red3'), (x0 + 60, y0 + 116, 'gold3')):
        cv.px(px_, py_, c); cv.px(px_ - 1, py_, K.rgb(c) and c)
        cv.px(px_ - 1, py_ - 1, c.replace(c[-1], str(min(5, int(c[-1]) + 1))) if c[-1].isdigit() else c)
        cv.px(px_, py_ + 1, c.replace(c[-1], str(max(0, int(c[-1]) - 2))))
        cv.px(px_ + 1, py_ + 1, 'wood2'); cv.px(px_ + 1, py_ + 2, 'wood3')
    # cobweb in the top right corner, across the frame and the cork
    from shapes import cobweb
    web = Canvas(W, H)
    cobweb(web, x1 - 2, y0 + 2, 16, 'stone3', 'stone2', 'tr')
    wm = web.a[..., 3] > 0
    cv.a[wm] = web.a[wm]
    # moss creeping in from the bottom corners, over the frame
    K.moss(cv, random.Random(7), x0 + 1, y1 - 1, 20, 8, stalks=1)
    K.moss(cv, random.Random(8), x0 + 2, y1 - 6, 12, 6)
    K.moss(cv, random.Random(81), x0 + 1, y1 - 12, 6, 5)
    K.moss(cv, random.Random(9), x1 - 22, y1 - 1, 21, 9, stalks=2)
    K.moss(cv, random.Random(10), x1 - 13, y1 - 7, 12, 7)
    K.moss(cv, random.Random(11), x1 - 7, y1 - 14, 6, 6)
    return K.outline(cv)


@remake('corkboard', 'drop', 'Old corkboard, empty: clustered cork, paler squares and pin holes where notes used to '
        'hang, a torn corner still pinned, a cracked and chipped frame, an empty brass hook, a cobweb and moss')
def corkboard():
    return corkboard_art()


# ---------------------------------------------------------------- notes
def paper(w, h, rng, base='paper3', top=2, tear_bottom=False, curl='br', fold=None, age=True):
    """A pinned scrap of paper: torn, uneven edges, lit from the upper left, foxed and
    yellowed toward its edges, an optional fold, a corner curling up to show the back.
    Returns (canvas, mask of the paper)."""
    cv = Canvas(w, h)
    yy, xx = K.grid(h, w)
    lo = int(base[-1])
    ramp = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
    # an uneven torn outline: edges wander by a pixel, a few bites
    m = np.zeros((h, w), bool)
    lj = [0] * h; rj = [0] * h; tj = [0] * w; bj = [0] * w
    for arr in (lj, rj):
        v = 0
        for i in range(len(arr)):
            if rng.random() < 0.25:
                v = max(0, min(1, v + rng.choice((-1, 1))))
            arr[i] = v
    for arr in (tj, bj):
        v = 0
        for i in range(len(arr)):
            if rng.random() < 0.3:
                v = max(0, min(1 if arr is tj else 2, v + rng.choice((-1, 1))))
            arr[i] = v
    for y in range(top, h - 1):
        for x in range(1, w - 1):
            if x < 1 + lj[y] or x > w - 2 - rj[y] or y < top + tj[x] or y > h - 2 - bj[x]:
                continue
            m[y, x] = True
    if tear_bottom:                                  # a torn-off bottom: a zigzag
        for x in range(w):
            for y in range(h - 4, h):
                if y > h - 3 - (x % 4 if (x // 4) % 2 == 0 else 3 - x % 4):
                    m[y, x] = False
    K.put(cv, m, base)
    # light: a brighter top-left, the lower right a step darker, yellowed edges
    K.put(cv, m & ((xx + yy * 1.4) < (w + h) * 0.35), ramp[min(4, lo + 1)])
    K.put(cv, m & ((xx - w) ** 2 + (yy - h) ** 2 < (min(w, h) * 0.45) ** 2), ramp[max(0, lo - 1)])
    if age:
        e = m & ~(K.sh(m, 1, 0) & K.sh(m, -1, 0) & K.sh(m, 0, 1) & K.sh(m, 0, -1))
        K.put(cv, e & ~K.sh(m, -1, 0), ramp[max(0, lo - 2)])
        K.put(cv, e & ~K.sh(m, 0, -1), ramp[max(0, lo - 2)])
        K.put(cv, e & (~K.sh(m, 1, 0) | ~K.sh(m, 0, 1)), ramp[min(4, lo + 1)])
    if fold is not None:                            # a crease: a lit ridge over a shaded valley
        K.put(cv, m & (yy == fold - 1), ramp[min(4, lo + 1)])
        K.put(cv, m & (yy == fold), ramp[max(0, lo - 1)])
    if curl:                                        # the corner lifts and shows the back of the sheet
        cs = 4 if w > 20 else 3
        ys, xs = np.nonzero(m)
        bx, by = xs.max(), ys.max()
        if curl == 'bl':
            bx = xs.min()
        sx = -1 if curl == 'br' else 1
        for i in range(cs + 1):
            for j in range(cs + 1 - i):
                X, Y = bx + sx * j, by - i
                if 0 <= X < w and 0 <= Y < h:
                    m[Y, X] = False
                    cv.a[Y, X] = 0
        for i in range(cs):
            for j in range(cs - i):
                X, Y = bx + sx * (cs - j), by - (cs - i) + j + 1 - cs + i
                X, Y = bx + sx * (cs - i - j), by - cs + 1 + j
                if 0 <= X < w and 0 <= Y < h and (i + j) < cs:
                    pass
        # the curled flap: a small triangle folded back over the paper, lit on its back
        for k in range(cs):
            for j in range(k + 1):
                X, Y = bx + sx * (cs - k + j), by - cs + k + 1 - j + j
                X, Y = bx + sx * (cs - k), by - cs + 1 + j
                if 0 <= X < w and 0 <= Y < h:
                    cv.px(X, Y, ramp[min(4, lo + 1)] if j < k else ramp[max(0, lo - 2)])
                    m[Y, X] = True
    return cv, m


def pin(cv, x, y, c):
    """A pushpin head: a round cap lit top-left with a glint, a dark rim, and its
    shadow on the paper."""
    r = int(c[-1])
    ramp = c[:-1]
    lit, dark, deep = f'{ramp}{min(4, r + 1)}', f'{ramp}{max(0, r - 1)}', f'{ramp}{max(0, r - 2)}'
    for (dx, dy, cc) in ((0, 0, c), (1, 0, c), (-1, 0, lit), (0, -1, lit), (1, -1, c), (-1, 1, dark), (0, 1, dark),
                         (1, 1, deep), (2, 0, dark), (2, 1, deep)):
        cv.px(x + dx, y + dy, cc)
    cv.px(x - 1, y - 1 + 1, 'white') if False else cv.px(x, y - 1, 'white')
    for (dx, dy) in ((1, 2), (2, 2), (3, 1), (3, 2)):
        p = cv.get(x + dx, y + dy)
        if p[3]:
            cv.shift(x + dx, y + dy, -2)


def _note_receipt(cv, m, rng, w, h, rows=None, total='10'):
    rows = rows or [('TEA', '3'), ('TEA', '3'), ('DANGO', '2'), ('MOCHI', '2')]
    y = 6
    for name, price in rows:
        if y > h - 13:
            break
        K.hand(cv, 3, y, name[:max(1, (w - (9 if price else 5)) // 4)], 'wood1', rng, slant=0, gap=1, light='wood2')
        if price:
            K.hand(cv, w - 6, y, price, 'wood1', rng, slant=0, gap=0)
        y += 7
    for x in range(2, w - 2):
        if m[h - 9, x]:
            cv.px(x, h - 9, 'red2' if x % 7 else 'red1')
    if total:
        K.hand(cv, w - 10, h - 7, total, 'red2', rng, slant=0, gap=0)


def _note_customer(cv, m, rng, w, h):
    """A sketch of a spirit customer: a mushroom-capped ghost in brown ink, hatched,
    with a question under it in red."""
    cx = w // 2
    cap = K.blob(h, w, [(cx - 12, 15), (cx - 8, 9), (cx, 7), (cx + 9, 9), (cx + 13, 15), (cx, 14)])
    K.put(cv, cap & m, 'paper2')
    K.put(cv, K.edge(cap) & m, 'wood1')
    for (dx, dy) in ((-6, 11), (-1, 9), (5, 11), (2, 12), (-9, 13)):
        cv.px(cx + dx, dy, 'paper4'); cv.px(cx + dx + 1, dy, 'paper4')     # pale spots on the cap
    body = K.blob(h, w, [(cx - 5, 15), (cx + 5, 15), (cx + 7, 24), (cx + 9, 31), (cx, 29), (cx - 9, 31), (cx - 7, 24)])
    K.put(cv, K.edge(body) & ~cap & m, 'wood1')
    for y in range(22, 31, 2):                                                # hatching on its shadow side
        cv.px(cx + 5, y, 'wood2'); cv.px(cx + 6, y + 1, 'wood2')
    cv.px(cx - 3, 19, 'ink'); cv.px(cx + 2, 19, 'ink'); cv.px(cx - 3, 20, 'ink'); cv.px(cx + 2, 20, 'ink')
    cv.px(cx - 1, 23, 'wood1'); cv.px(cx, 23, 'wood1')
    K.hand(cv, 4, h - 8, 'GUEST?', 'red2', rng, slant=0, gap=0, light='red1')


def _note_map(cv, m, rng, w, h):
    """A scrap of a hand-drawn map: the river in blue, two trees, the road dotted in
    red to an X, a label."""
    for k in range(9):                                       # the river, a wavy blue band
        x = 3 + k * 4
        for j in range(4):
            y = 8 + int(round(1.2 * math.sin((x + j) * 0.5)))
            if x + j < w and m[y, x + j]:
                cv.px(x + j, y, 'water2' if j % 2 else 'sky2')
                if m[y + 1, x + j]:
                    cv.px(x + j, y + 1, 'water1')
    pts = [(5, h - 9), (12, h - 14), (20, h - 11), (29, 13)]
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        n = max(abs(xb - xa), abs(yb - ya))
        for k in range(0, n, 2):
            cv.px(xa + (xb - xa) * k // n, ya + (yb - ya) * k // n, 'red2')
    x, y = pts[-1]
    for k in range(-2, 3):
        cv.px(x + k, y + k, 'red3'); cv.px(x + k, y - k, 'red3')
    for (tx, ty) in ((8, 18), (25, 22)):
        cv.px(tx, ty - 1, 'leaf3'); cv.px(tx - 1, ty, 'leaf2'); cv.px(tx, ty, 'leaf3'); cv.px(tx + 1, ty, 'leaf1')
        cv.px(tx, ty + 1, 'wood1')
    K.hand(cv, 4, h - 8, 'MILL', 'wood1', rng, slant=0, gap=0, light='wood2')


def _note_tab(cv, m, rng, w, h):
    """The unpaid tab: a red heading, a scowling face, the customer, the cups, and
    tally marks, the last struck through."""
    K.hand(cv, 3, 5, 'UNPAID', 'red2', rng, slant=0, gap=0, light='red1')
    for x in range(3, w - 3):
        cv.px(x, 11, 'red1' if x % 5 else 'red2')
    cx = w // 2
    face = K.ell(h, w, cx, 18.5, 5.5, 5.0)
    K.put(cv, K.edge(face), 'wood1')
    cv.px(cx - 3, 16, 'wood1'); cv.px(cx - 2, 17, 'ink'); cv.px(cx + 3, 16, 'wood1'); cv.px(cx + 2, 17, 'ink')
    cv.px(cx - 2, 21, 'wood1'); cv.px(cx - 1, 20, 'wood1'); cv.px(cx, 20, 'wood1'); cv.px(cx + 1, 20, 'wood1'); cv.px(cx + 2, 21, 'wood1')
    K.hand(cv, 4, 27, 'MOSS', 'wood1', rng, slant=0, gap=0, light='wood2')
    for k in range(4):                                            # tally: four strokes and a slash
        cv.line(5 + k * 2, 34, 5 + k * 2, 38, 'wood1')
    cv.line(4, 38, 12, 34, 'red2')
    cv.line(15, 34, 15, 38, 'wood1'); cv.line(17, 34, 17, 38, 'wood1')
    K.hand(cv, 4, 41, 'CUPS', 'wood1', rng, slant=0, gap=0)


def _note_photo(cv, m, rng, w, h):
    """An old photograph with a white border: a figure in a hat before the teahouse,
    sepia and faded at one corner, a crease across it, the date on the border."""
    yy, xx = K.grid(h, w)
    img = (xx >= 4) & (xx < w - 4) & (yy >= 5) & (yy < h - 12) & m
    K.put(cv, img, 'wood2')
    K.put(cv, img & (yy < 5 + (h - 17) // 2), 'paper1')                       # the sky, faded
    K.put(cv, img & (yy < 9) & (xx < 12), 'paper2')                           # bleached corner
    roof = K.poly(h, w, [(w - 6, 14), (w - 14, 14), (w - 11, 11), (w - 7, 11)])
    K.put(cv, roof & img, 'wood1')
    K.put(cv, img & (xx >= w - 13) & (xx < w - 6) & (yy >= 14) & (yy < 20), 'wood3')
    cv.px(w - 10, 16, 'wood0'); cv.px(w - 10, 17, 'wood0')
    fig = K.blob(h, w, [(9, 18), (11, 13), (14, 13), (16, 18), (17, 26), (8, 26)])
    K.put(cv, fig & img, 'wood1')
    K.put(cv, K.ell(h, w, 12.5, 13, 2.2, 2.3) & img, 'wood3')                 # the face
    K.put(cv, K.ell(h, w, 12.5, 11, 5.0, 1.3) & img, 'wood0')                 # the hat brim
    K.put(cv, img & (yy == 22) & (xx > 4), 'paper1')                          # a crease across the print
    K.hand(cv, 4, h - 9, '1962', 'wood1', rng, slant=0, gap=0, light='wood2')


def _note_talisman(cv, m, rng, w, h):
    """An ofuda: brush strokes down the strip in black ink, a red seal at the foot."""
    from propkit import glyph
    for k in range(4):
        glyph(cv, rng, 3, 5 + k * 9, 7, 'ink')
        cv.px(3 + rng.randint(0, 6), 5 + k * 9 + rng.randint(0, 6), 'stone1')   # a dry-brush skip
    cv.rect(3, h - 11, 7, 7, 'red3')
    cv.hline(3, 9, h - 11, 'red4'); cv.vline(9, h - 11, h - 5, 'red2'); cv.hline(3, 9, h - 5, 'red2')
    cv.px(5, h - 9, 'red5'); cv.px(7, h - 7, 'red1'); cv.px(5, h - 7, 'red1')


NOTES = [('note_receipt', 18, 42, 'red3', 'paper4', dict(tear_bottom=True, curl=None), _note_receipt, 'A till receipt'),
         ('note_spirit_customer', 34, 42, 'jade3', 'paper3', dict(fold=26), _note_customer, 'A sketch of a spirit guest'),
         ('note_unpaid_tab', 28, 48, 'red3', 'paper3', dict(curl='bl'), _note_tab, 'The unpaid tab'),
         ('note_map_scrap', 38, 32, 'gold3', 'paper2', dict(), _note_map, 'A torn scrap of map'),
         ('note_order_slip', 28, 36, 'jade3', 'paper3', dict(fold=20),
          lambda cv, m, r, w, h: _note_receipt(cv, m, r, w, h, [('2 SEN', ''), ('1 MATCHA', ''), ('NO SUGAR', '')], None),
          'An order slip'),
         ('note_photo', 30, 42, 'sky2', 'paper4', dict(curl='bl'), _note_photo, 'An old photograph'),
         ('note_talisman', 14, 50, 'red3', 'paper4', dict(curl=None), _note_talisman, 'An ofuda talisman'),
         ('note_recipe_scrap', 36, 32, 'gold3', 'paper2', dict(),
          lambda cv, m, r, w, h: _note_receipt(cv, m, r, w, h, [('MATCHA 2', ''), ('WATER 80C', '')], None),
          'A recipe scrap')]


def note_art(i):
    name, w, h, pin_c, base, kw, fn, _ = NOTES[i]
    rng = random.Random(3010 + i)
    cv, m = paper(w, h, rng, base, top=2, **kw)
    fn(cv, m, rng, w, h)
    # writing only on the paper
    cv.a[~m] = 0
    if name == 'note_receipt':
        pass
    # a tea ring on some, a pin on all
    if i in (1, 3, 7):
        cxr, cyr = w * 0.65, h * 0.55
        ring = K.ell(h, w, cxr, cyr, 4.2, 3.4) & ~K.ell(h, w, cxr, cyr, 3.2, 2.4) & m
        yy, xx = K.grid(h, w)
        K.shift(cv, ring & ((xx + yy) % 4 != 0), -1)
    pin(cv, w // 2, 2, pin_c)
    return cv


for _i, _nt in enumerate(NOTES):
    def _mk(i=_i):
        return note_art(i)
    remake(_nt[0], 'drop', f'{_nt[7]}, pinned for the corkboard: torn edges, a curling corner, handwriting in runes')(_mk)


# ---------------------------------------------------------------- scroll
def scroll_art():
    """Kakejiku: hung by a twisted cord from a nail, a half-round top rod, two futai
    strips, a jade brocade mount with a gold kinran lattice and gold ichimonji bands,
    the paper with CHAI TEA brushed down it (dry-brush edges, a splatter), a red seal,
    foxing, a water stain with a tide line, a torn corner, and the roller with its knobs."""
    from pixel import FONT
    rng = random.Random(3100)
    W, H = 60, 142
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    ox, oy = 1, 1                                   # art origin (the old art's 0, 0)
    w, h = 58, 140
    X, Y = xx - ox, yy - oy
    # cord from the nail to both ends of the rod, twisted (alternating tones)
    for (ex, ey) in ((6, 9), (w - 7, 9)):
        n = 30
        for k in range(n + 1):
            t = k / n
            x = 29 + (ex - 29) * t
            y = 1 + (ey - 1) * t + 1.2 * math.sin(math.pi * t)
            cv.px(int(round(x)) + ox, int(round(y)) + oy, 'paper2' if k % 3 else 'paper0')
    cv.px(29 + ox, 0 + oy, 'stone1'); cv.px(28 + ox, 0 + oy, 'stone3'); cv.px(30 + ox, 1 + oy, 'wood0')   # the nail
    # top rod: a half-round bar
    rod = (X >= 2) & (X <= w - 3) & (Y >= 9) & (Y <= 13)
    for i, c in enumerate(('wood5', 'wood4', 'wood3', 'wood2', 'wood1')):
        K.put(cv, rod & (Y == 9 + i), c)
    K.put(cv, rod & ((X == 2) | (X == w - 3)), 'wood2')
    for ex in (6, w - 7):
        cv.px(ex + ox, 9 + oy, 'gold3'); cv.px(ex + ox, 8 + oy, 'gold2'); cv.px(ex + 1 + ox, 9 + oy, 'gold1')
    # the mount: jade, with the upper (ten) and lower (chi) panels in brocade
    mount = (X >= 4) & (X <= w - 5) & (Y >= 14) & (Y <= h - 18)
    K.put(cv, mount, 'jade2')
    K.put(cv, mount & (X == 4), 'jade3'); K.put(cv, mount & (X == w - 5), 'jade1')
    K.put(cv, mount & (X == 5), 'jade3')
    ten = mount & (Y >= 14) & (Y <= 24)
    chi = mount & (Y >= h - 30) & (Y <= h - 18)
    for reg in (ten, chi):                          # kinran: a lattice of small gold diamonds
        K.put(cv, reg & ((X + Y) % 6 == 0) & ((X - Y) % 6 == 0), 'gold1')
        K.put(cv, reg & ((X + Y) % 6 == 3) & ((X - Y) % 6 == 3), 'jade3')
    K.put(cv, mount & (Y == 14), 'jade1')                                     # under the rod
    # gentle cockling of the silk: two soft ridges across
    for ry in (40, 86):
        K.shift(cv, mount & (Y == ry), 1, only=('jade',))
        K.shift(cv, mount & (Y == ry + 1), -1, only=('jade',))
    # paper panel and its gold ichimonji bands
    px0, py0, pw, ph = 10, 28, w - 20, h - 60
    K.put(cv, (X >= px0) & (X < px0 + pw) & (Y >= py0 - 3) & (Y < py0 - 1), 'gold2')
    K.put(cv, (X >= px0) & (X < px0 + pw) & (Y == py0 - 3), 'gold3')
    K.put(cv, (X >= px0) & (X < px0 + pw) & (Y >= py0 + ph + 1) & (Y < py0 + ph + 3), 'gold2')
    K.put(cv, (X >= px0) & (X < px0 + pw) & (Y == py0 + ph + 2), 'gold1')
    pap = (X >= px0) & (X < px0 + pw) & (Y >= py0 - 1) & (Y <= py0 + ph)
    K.put(cv, pap, 'paper3')
    K.put(cv, pap & (X == px0), 'paper2'); K.put(cv, pap & (X == px0 + 1), 'paper4')   # the mount's edge shades it
    K.put(cv, pap & (X == px0 + pw - 1), 'paper2')
    # piping along the mount's inner edges, and a faint damask stripe down the side margins
    for (lx, c1, c2) in ((px0 - 2, 'jade3', 'jade1'), (px0 + pw + 1, 'jade3', 'jade1')):
        K.put(cv, mount & (X == lx) & (Y > 24) & (Y < py0 + ph + 4), c1)
        K.put(cv, mount & (X == lx + 1) & (Y > 24) & (Y < py0 + ph + 4) & ~pap, c2)
    side = mount & ~ten & ~chi & ((X < px0 - 2) | (X > px0 + pw + 2)) & (X > 5) & (X < w - 6)
    K.put(cv, side & ((Y + (X % 2) * 3) % 6 == 0), 'jade3')
    K.put(cv, pap & (Y == py0 - 1), 'paper1')                                 # the band's shadow on the paper
    # foxing: small brown spots in clusters
    for (fx, fy) in ((14, 40), (15, 41), (36, 34), (40, 70), (41, 71), (13, 96), (38, 104), (16, 60)):
        if pap[fy + oy, fx + ox]:
            cv.px(fx + ox, fy + oy, 'paper1' if (fx + fy) % 2 else 'paper2')
    # brushed lettering down the paper: CHAI TEA, turned to run down it
    word = 'CHAI TEA'
    sc = 2
    lw = len(word) * (3 * sc + 2) - 2
    strip = np.zeros((5 * sc + 2, lw + 2), bool)
    for k, ch in enumerate(word):
        rows = FONT.get(ch)
        for gy, row in enumerate(rows):
            for gx, c in enumerate(row):
                if c == '#':
                    strip[1 + gy * sc:1 + (gy + 1) * sc, 1 + k * (3 * sc + 2) + gx * sc:1 + k * (3 * sc + 2) + (gx + 1) * sc] = True
    rot = np.rot90(strip, -1)
    th, tw = rot.shape
    tx, ty = px0 + (pw - tw) // 2 - 3, py0 + (ph - th) // 2
    ink = np.zeros((H, W), bool)
    ink[ty + oy:ty + oy + th, tx + ox:tx + ox + tw] = rot
    K.put(cv, ink, 'ink')
    # brush character: the stroke ends dry out (grey, broken), ink pools where the brush lands
    ends = ink & ~K.sh(ink, 0, -1) & K.sh(ink, 0, 1)                         # bottom ends of strokes
    K.put(cv, ends & ((xx + yy) % 2 == 0), 'stone1')
    starts = ink & ~K.sh(ink, 0, 1)
    K.put(cv, K.sh(starts, -1, 0) & pap & ~ink & ((xx * 3 + yy) % 4 == 0), 'stone2')
    for (sx, sy) in ((tx + tw + 2, ty + 20), (tx - 2, ty + 47), (tx + tw + 1, ty + 21)):
        cv.px(sx + ox, sy + oy, 'ink1')                                     # splatter
    # red seal with a carved rune
    sx, sy = px0 + pw - 9, py0 + ph - 15
    seal = (X >= sx) & (X < sx + 6) & (Y >= sy) & (Y < sy + 6)
    K.put(cv, seal, 'red3')
    for (dx, dy) in ((1, 1), (2, 1), (3, 1), (1, 2), (1, 3), (2, 3), (3, 3), (3, 4), (4, 2)):
        cv.px(sx + dx + ox, sy + dy + oy, 'paper4')
    cv.px(sx + ox, sy + 5 + oy, 'paper3'); cv.px(sx + 5 + ox, sy + oy, 'paper3')     # uneven stamp edge
    # water stain: a tide line rising from the bottom left corner
    wob = 1.5 * np.sin(Y * 0.45) + 1.0 * np.sin(X * 0.7)
    stain = pap & (((X - px0) ** 2 / 300.0 + (py0 + ph - Y) ** 2 / 900.0 + wob * 0.03) < 1) & ~ink
    K.shift(cv, stain, -1, only=('paper',))
    tide = stain & ~(K.sh(stain, 1, 0) & K.sh(stain, 0, -1) & K.sh(stain, -1, 0) & K.sh(stain, 0, 1)) & pap
    K.shift(cv, tide & (X > px0), -1, only=('paper',))
    # a torn corner at the bottom right of the paper, the mount showing behind
    for k in range(7):
        for j in range(k + 1):
            x_, y_ = px0 + pw - 1 - (6 - k) + j - j, py0 + ph - (6 - k)
            x_ = px0 + pw - 1 - j
            y_ = py0 + ph - (6 - k)
            if j <= k - 1:
                cv.px(x_ + ox, y_ + oy, 'jade1' if j == 0 else 'jade2')
    # fraying threads at the mount's lower corners
    for (fx, fy) in ((4, h - 19), (5, h - 18), (w - 5, h - 19), (w - 6, h - 18)):
        cv.px(fx + ox, fy + 1 + oy, 'jade3')
    # futai: two narrow strips hanging from the rod over the upper panel
    for fx in (17, w - 21):
        strip_ = (X >= fx) & (X < fx + 4) & (Y >= 14) & (Y <= 24)
        K.put(cv, strip_, 'jade3')
        K.put(cv, strip_ & (X == fx), 'jade4'); K.put(cv, strip_ & (X == fx + 3), 'jade1')
        K.put(cv, strip_ & (Y == 24), 'jade1')
        cv.px(fx + 1 + ox, 24 + oy, 'paper4'); cv.px(fx + 2 + ox, 24 + oy, 'paper3')      # the little tufts
        K.put(cv, K.sh(strip_, 1, 1) & ~strip_ & (Y > 14) & (Y < 26) & mount, 'jade1')
    # bottom roller with its knobs
    ry0 = h - 17
    roll = (X >= 3) & (X <= w - 4) & (Y >= ry0) & (Y <= ry0 + 5)
    for i, c in enumerate(('wood4', 'wood5', 'wood4', 'wood3', 'wood2', 'wood1')):
        K.put(cv, roll & (Y == ry0 + i), c)
    for kx in (0, w - 4):
        knob = (X >= kx) & (X <= kx + 3) & (Y >= ry0 - 1) & (Y <= ry0 + 6)
        K.put(cv, knob, 'paper2')
        K.put(cv, knob & (X == kx), 'paper4'); K.put(cv, knob & (X == kx + 1), 'paper3')
        K.put(cv, knob & (X == kx + 3), 'paper1'); K.put(cv, knob & (Y == ry0 + 6), 'paper0')
        K.put(cv, knob & (Y == ry0 - 1) & (X > kx) & (X < kx + 3), 'paper3')
    # the mount's shadow under the rod and the roller's shadow above
    K.shift(cv, mount & (Y == 15), -1, only=('jade', 'gold'))
    return K.outline(cv)


@remake('kakejiku_scroll', 'drop', 'Hanging scroll: CHAI TEA brushed down it, a red seal, futai strips, a jade brocade '
        'mount with gold thread, foxing, a water stain and a torn corner')
def scroll():
    return scroll_art()


# ---------------------------------------------------------------- small turned things (cabinet and shelf)
def jar(w, h, ramp, cuts=None, lid=None, neck=0.62, shoulder=0.3, ry=1.6, seed=0):
    """A small shaded jar on its own canvas (w, h incl. a 1 px margin, not outlined):
    a shouldered body, a short neck and rim, an optional lid or cork."""
    cv = Canvas(w, h)
    cx = w / 2
    r = w / 2 - 1.2
    top = 2.5 if lid else 2.0

    def hw(t):
        if t < 0.12:
            return r * neck
        tt = (t - 0.12) / 0.88
        return r * (neck + (1 - neck) * math.sin(math.pi * min(1, tt / (shoulder * 2))) if tt < shoulder else
                    1.0 - 0.25 * ((tt - shoulder) / (1 - shoulder)) ** 2)
    m, v, u = K.vessel(h, w, cx, top, h - 2.2, hw, ry)
    K.snap(cv, m, v, ramp, cuts or [0.3, 0.5, 0.72, 0.95][:len(ramp) - 1])
    rimm = K.ell(h, w, cx, top, r * neck, ry * 0.8)
    K.put(cv, rimm, ramp[-1] if not lid else lid[1])
    K.put(cv, rimm & K.ell(h, w, cx + 0.3, top + 0.2, r * neck - 1, max(0.5, ry * 0.8 - 0.6)), ramp[0] if not lid else lid[0])
    if lid:
        cork = K.ell(h, w, cx, top - 0.6, r * neck * 0.8, ry * 0.9)
        K.put(cv, cork, lid[1]); K.put(cv, cork & (np.mgrid[0:h, 0:w][1] + 0.5 > cx), lid[0])
    # a highlight on the shoulder
    hx = int(cx - r * 0.5)
    for y in range(int(top + 3), int(top + 5 + h * 0.15)):
        if m[y, hx]:
            cv.px(hx, y, ramp[-1])
    return cv


# ---------------------------------------------------------------- glazed cabinet
def cabinet_art():
    """A jade wall cabinet: a dark carcass with a gilt cornice (the gilding rubbed),
    the left door hanging open (its glass catching the sky, one pane cracked), shelves
    of jars and cups inside in the shadow, the right door shut - a lattice of glass
    over the teaware, greened by the glass - a raised panel below, brass hinges and a
    knob, paint flaking to the wood, a cobweb and dust on the cornice."""
    rng = random.Random(3200)
    W, H = 214, 102
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    o = 1
    w, h = 212, 100
    X, Y = xx - o, yy - o
    body = (X >= 0) & (X < w) & (Y >= 6) & (Y < h)
    K.put(cv, body, 'wood2')
    tmp = Canvas(W, H)
    WG.boards(tmp, o, 6 + o, w, h - 6, 'wood', 2, 21.7, 'v', size=26, ring=3.0)
    cv.a[body] = tmp.a[body]
    # cornice: a lit top, a gilt band, a shadowed underside
    corn = (X >= -1) & (X <= w) & (Y >= 0) & (Y < 8) & (xx >= 0) & (xx < W)
    K.put(cv, corn, 'wood3')
    K.put(cv, corn & (Y == 0), 'wood5'); K.put(cv, corn & (Y == 1), 'wood4')
    K.put(cv, corn & (Y >= 2) & (Y <= 4), 'gold2'); K.put(cv, corn & (Y == 2), 'gold3'); K.put(cv, corn & (Y == 4), 'gold1')
    K.put(cv, corn & (Y == 6), 'wood2'); K.put(cv, corn & (Y == 7), 'wood1')
    for x0_ in (30, 31, 32, 33, 88, 89, 140, 141, 142, 180):                # gilding rubbed off
        cv.px(x0_ + o, 3 + o, 'wood3'); cv.px(x0_ + o, 2 + o, 'wood4')
    for x0_ in range(4, w - 4, 9):                                         # dust on the cornice top
        cv.px(x0_ + o + (x0_ % 4), o, 'stone4')
    dw = (w - 14) // 2
    for i in range(2):
        x = 6 + i * (dw + 2)
        # the inside: a dark back, two shelves with lit front edges, jars and cups in the shade
        ins = (X >= x + 3) & (X < x + dw - 3) & (Y >= 11) & (Y < 68)
        K.put(cv, ins, 'wood0')
        K.put(cv, ins & (X > x + dw - 12), 'ink')
        for sy in (39, 66):
            K.put(cv, (X >= x + 3) & (X < x + dw - 3) & (Y == sy), 'wood3')
            K.put(cv, (X >= x + 3) & (X < x + dw - 3) & (Y == sy + 1), 'wood2')
            K.put(cv, (X >= x + 3) & (X < x + dw - 3) & (Y == sy - 1), 'wood1')
        glazes = [(['jade0', 'jade1', 'jade2', 'jade3', 'jade4'], None), (['paper0', 'paper1', 'paper2', 'paper3', 'paper4'], None),
                  (['red0', 'red1', 'red2', 'red3', 'red4'], ('wood1', 'wood3')), (['stone0', 'stone1', 'stone2', 'stone3', 'stone4'], None)]
        for k in range(4):
            jx = x + 9 + k * 22
            ramp, lid = glazes[(k + i * 2) % 4] if i == 0 else (['jade0', 'jade1', 'jade2', 'jade3'], ('wood1', 'wood2'))
            j = jar(16, 20, ramp, lid=lid if (k + i) % 2 == 0 else None, seed=k)
            K.outline(j)
            cv.blit(j, jx + o, 19 + o)
            cup = Canvas(14, 11)
            m_, v_, u_ = K.vessel(11, 14, 7, 2.6, 8.4, lambda t: 5.6 - 1.2 * t ** 2, 1.6)
            K.snap(cup, m_, v_, ['paper0', 'paper1', 'paper2', 'paper3', 'paper4'], [0.3, 0.5, 0.72, 0.95])
            K.put(cup, K.ell(11, 14, 7, 2.6, 5.6, 1.6), 'paper4')
            K.put(cup, K.ell(11, 14, 7.2, 2.8, 4.4, 1.0), 'paper1')
            K.outline(cup)
            cv.blit(cup, jx + 1 + o, 55 + o)
        # the inside darkens toward the back corners and under the shelves
        K.shift(cv, ins & ((Y < 14) | (X < x + 6)), -1)
        if i == 0:
            # door hanging open, swung out toward us: foreshortened, its glass reflecting the room's light
            dx0 = x - 20
            door = K.poly(H, W, [(dx0 + o, 8 + o), (dx0 + 26 + o, 11 + o), (dx0 + 26 + o, h - 6 + o), (dx0 + o, h - 2 + o)])
            K.put(cv, door, 'jade2')
            K.put(cv, door & (X < dx0 + 3), 'jade4'); K.put(cv, door & (X > dx0 + 23), 'jade1')
            glass = K.poly(H, W, [(dx0 + 5 + o, 15 + o), (dx0 + 22 + o, 17 + o), (dx0 + 22 + o, 62 + o), (dx0 + 5 + o, 62 + o)])
            K.put(cv, glass, 'sky1')
            K.put(cv, glass & (Y > 40), 'sky0')
            for k in range(3):                                                      # sky light in the glass
                cv.line(dx0 + 7 + k * 5 + o, 17 + o, dx0 + 11 + k * 5 + o, 58 + o, 'sky3' if k != 1 else 'sky2')
            cv.line(dx0 + 8 + o, 17 + o, dx0 + 12 + o, 58 + o, 'sky4')
            cv.line(dx0 + 14 + o, 30 + o, dx0 + 20 + o, 44 + o, 'cloud2')            # a crack across the pane
            cv.line(dx0 + 17 + o, 36 + o, dx0 + 13 + o, 48 + o, 'cloud1')
            K.put(cv, door & (Y >= 38 + o - 1) & (Y <= 39 + o - 1) & (X > dx0 + 4) & (X < dx0 + 23), 'jade1')   # glazing bar
            K.put(cv, door & (Y == 38) & (X > dx0 + 4) & (X < dx0 + 23), 'jade3')
            panel = K.poly(H, W, [(dx0 + 5 + o, 68 + o), (dx0 + 22 + o, 69 + o), (dx0 + 22 + o, h - 10 + o), (dx0 + 5 + o, h - 8 + o)])
            K.put(cv, panel, 'jade1'); K.put(cv, panel & K.sh(panel, 1, 1) & K.sh(panel, -1, -1), 'jade2')
            K.put(cv, door & (X == dx0 + 25), 'jade0')
            for hy in (22, h - 26):                                                  # hinges on the carcass edge
                K.put(cv, (X >= x - 1) & (X <= x + 1) & (Y >= hy) & (Y < hy + 7), 'gold2')
                cv.px(x + o, hy + o, 'gold4'); cv.px(x + 1 + o, hy + 6 + o, 'gold0')
            for (cx_, cy_) in ((dx0 + 9, 74), (dx0 + 18, 86)):                         # paint flaked off the door
                cv.px(cx_ + o, cy_ + o, 'wood3'); cv.px(cx_ + 1 + o, cy_ + o, 'wood4'); cv.px(cx_ + o, cy_ + 1 + o, 'wood2')
            # the lower part of the opening shows the bottom shelf's front and a drawer
            low = (X >= x + 3) & (X < x + dw - 3) & (Y >= 68) & (Y < h - 10)
            K.put(cv, low, 'wood1')
            K.put(cv, low & (Y == 68), 'wood3')
            K.put(cv, (X >= x + 30) & (X < x + 60) & (Y >= 76) & (Y < 86), 'wood2')
            K.put(cv, (X >= x + 30) & (X < x + 60) & (Y == 76), 'wood3')
            cv.px(x + 45 + o, 80 + o, 'gold3'); cv.px(x + 46 + o, 80 + o, 'gold2')
        else:
            # closed door: jade frame over wood, a lattice of glass above, a raised panel below
            gx0, gy0, gw, gh = x + 6, 14, dw - 12, 48
            glass = (X >= gx0) & (X < gx0 + gw) & (Y >= gy0) & (Y < gy0 + gh)
            door = (X >= x) & (X < x + dw) & (Y >= 9) & (Y < h - 9)
            frm = door & ~glass
            K.put(cv, frm, 'jade2')
            K.put(cv, frm & (Y == 9), 'jade4'); K.put(cv, frm & (X == x), 'jade4'); K.put(cv, frm & (X == x + 1), 'jade3')
            K.put(cv, frm & (X == x + dw - 1), 'jade0'); K.put(cv, frm & (Y == h - 10), 'jade0')
            # behind the glass: the teaware a step darker, the dark of the cabinet turned green by the glass
            back = glass & np.isin(cv.a[..., 0], [PAL['wood0'][0], PAL['ink'][0]]) & \
                np.all((cv.a[..., :3] == np.array(PAL['wood0'], np.uint8)) | (cv.a[..., :3] == np.array(PAL['ink'], np.uint8)), axis=-1)
            K.shift(cv, glass & ~back, -1)
            K.put(cv, back, 'jade0')
            K.put(cv, back & (Y < gy0 + 4), 'ink')
            for gx in range(gx0, gx0 + gw + 1, 20):                                   # muntins, lit on the left
                K.put(cv, (X == gx) & (Y >= gy0) & (Y < gy0 + gh), 'jade3')
                K.put(cv, (X == gx + 1) & (Y >= gy0) & (Y < gy0 + gh), 'jade1')
            K.put(cv, (X >= gx0) & (X < gx0 + gw) & (Y == gy0 + 24), 'jade3')
            K.put(cv, (X >= gx0) & (X < gx0 + gw) & (Y == gy0 + 25), 'jade1')
            K.put(cv, (X >= gx0 - 1) & (X <= gx0 + gw) & (Y == gy0 - 1), 'jade0')       # the frame's inner edge
            K.put(cv, (X == gx0 - 1) & (Y >= gy0) & (Y < gy0 + gh), 'jade0')
            for k in range(4):                                                      # glints on the panes
                bx = gx0 + 4 + k * 20
                cv.line(bx + o, gy0 + 3 + o, bx + 5 + o, gy0 + 15 + o, 'sky3')
                cv.line(bx + 2 + o, gy0 + 3 + o, bx + 4 + o, gy0 + 8 + o, 'cloud2')
                cv.line(bx + 1 + o, gy0 + 29 + o, bx + 4 + o, gy0 + 36 + o, 'sky2')
            # raised panel with bevels
            px0, py0, pw, ph = x + 8, gy0 + gh + 5, dw - 16, h - gy0 - gh - 22
            pan = (X >= px0) & (X < px0 + pw) & (Y >= py0) & (Y < py0 + ph)
            K.put(cv, pan, 'jade2')
            K.put(cv, pan & ((Y == py0) | (X == px0)), 'jade4')
            K.put(cv, pan & ((Y == py0 + ph - 1) | (X == px0 + pw - 1)), 'jade0')
            K.put(cv, pan & ((Y == py0 + 1) | (X == px0 + 1)) & (Y < py0 + ph - 1) & (X < px0 + pw - 1), 'jade3')
            K.put(cv, pan & ((Y == py0 + ph - 2) | (X == px0 + pw - 2)) & (Y > py0) & (X > px0), 'jade1')
            # flaking paint: the wood shows through in a few chips
            for (cx_, cy_, cw, ch_) in ((x + 70, 70, 6, 3), (x + 12, 30, 2, 5), (x + 88, 44, 3, 4), (x + 30, 84, 5, 2)):
                for yy_ in range(cy_, cy_ + ch_):
                    for xx_ in range(cx_, cx_ + cw):
                        if door[yy_ + o, xx_ + o] and not glass[yy_ + o, xx_ + o]:
                            cv.px(xx_ + o, yy_ + o, 'wood3' if (yy_ == cy_ or xx_ == cx_) else 'wood4')
                for xx_ in range(cx_, cx_ + cw):
                    if door[cy_ + ch_ + o, xx_ + o]:
                        cv.px(xx_ + o, cy_ + ch_ + o, 'jade1')
            # brass hinges and a knob
            for hy in (22, h - 32):
                hm = (X >= x - 1) & (X <= x + 2) & (Y >= hy) & (Y < hy + 8)
                K.put(cv, hm, 'gold2'); K.put(cv, hm & (Y == hy), 'gold4'); K.put(cv, hm & (Y == hy + 7), 'gold0')
                K.put(cv, hm & (X == x + 2), 'gold1')
                cv.px(x + o, hy + 3 + o, 'gold0')
            kx, ky = x + 8, h // 2 + 6
            knob = K.ell(H, W, kx + o + 0.5, ky + o + 0.5, 2.2, 2.2)
            K.put(cv, knob, 'gold2'); cv.px(kx - 1 + o, ky - 1 + o, 'gold4'); cv.px(kx + 1 + o, ky + 1 + o, 'gold0')
            K.put(cv, K.sh(knob, 1, 2) & ~knob & door, 'jade0')
    # the plinth
    pl = (X >= 0) & (X < w) & (Y >= h - 8) & (Y < h)
    K.put(cv, pl, 'wood3')
    K.put(cv, pl & (Y == h - 8), 'wood4'); K.put(cv, pl & (Y == h - 7), 'wood2'); K.put(cv, pl & (Y == h - 1), 'wood1')
    grain_lines(cv, pl & (Y > h - 7) & (Y < h - 1), 'h', rng, 'wood2', every=2)
    K.put(cv, pl & (Y == h - 8) & (X > 120) & (X < 128), 'wood5')                 # a scuff
    from shapes import cobweb
    web = Canvas(W, H)
    cobweb(web, w - 3 + o, 9 + o, 16, 'stone3', 'stone2', 'tr')
    wm = (web.a[..., 3] > 0)
    cv.a[wm] = web.a[wm]
    return K.outline(cv)


@remake('glazed_cabinet', 'drop', 'Jade storage cabinet: glazed lattice doors over teaware, one door hanging open with a '
        'cracked pane, the gilt rubbed off the cornice, flaking paint and a cobweb')
def cabinet():
    return cabinet_art()


# ---------------------------------------------------------------- teaware shelf
def shelf_art():
    """A thick open shelf: the lit top seen from above with its dust and cup rings,
    the front edge with grain and a split, three brackets with their lit faces, nails,
    a worn dip in the middle."""
    rng = random.Random(3300)
    W, H = 214, 20
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    o = 1
    w = 212
    X, Y = xx - o, yy - o
    top = (X >= 0) & (X < w) & (Y >= 0) & (Y < 2)
    front = (X >= 0) & (X < w) & (Y >= 2) & (Y < 7)
    K.put(cv, top, 'wood5'); K.put(cv, top & (Y == 1), 'wood4')
    K.put(cv, front, 'wood3')
    K.put(cv, front & (Y == 2), 'wood4'); K.put(cv, front & (Y == 6), 'wood1')
    grain_lines(cv, front & (Y > 2) & (Y < 6), 'h', rng, 'wood2', every=1, seg=(6, 24), gap=(3, 10), light='wood4')
    for x in range(140, 168):                                                   # a split along the front
        cv.px(x + o, 4 + o, 'wood1')
    cv.px(140 + o, 5 + o, 'wood1')
    for (rx, rw) in ((30, 6), (96, 5), (160, 6)):                               # cup rings and dust on the top
        cv.px(rx + o, o, 'wood4'); cv.px(rx + rw + o, o, 'wood4'); cv.px(rx + 1 + o, 1 + o, 'wood3'); cv.px(rx + rw - 1 + o, 1 + o, 'wood3')
    for (x0_, x1_) in ((8, 20), (60, 66), (118, 134), (186, 194)):              # drifts of dust on the top
        for x in range(x0_, x1_):
            if (x * 7) % 5 < 3:
                cv.px(x + o, o, 'wood6')
    for (kx, ky) in ((52, 4), (122, 3)):                                        # knots in the front edge
        cv.px(kx + o, ky + o, 'wood1'); cv.px(kx + 1 + o, ky + o, 'wood2'); cv.px(kx - 1 + o, ky + o, 'wood2')
        cv.px(kx + o, ky - 1 + o, 'wood4'); cv.px(kx + o, ky + 1 + o, 'wood2')
    K.put(cv, front & (X == 0), 'wood4'); K.put(cv, front & (X == w - 1), 'wood2')
    # brackets: braces under the board, lit on the left face
    for bx in (12, w // 2 - 4, w - 20):
        for k in range(11):
            wdt = max(1, 8 - int(k * 0.75))
            for j in range(wdt):
                c = 'wood3' if j > 1 else 'wood4'
                if j == wdt - 1:
                    c = 'wood1'
                cv.px(bx + j + o, 7 + k + o, c)
        cv.px(bx + 1 + o, 8 + o, 'stone1'); cv.px(bx + 1 + o, 7 + o, 'wood2')      # a nail
        for k in range(7):
            cv.px(bx + 8 - k + o, 7 + o, 'wood1')                               # the board's shadow on the bracket
    for nx in (5, w - 6):
        cv.px(nx + o, 4 + o, 'stone1'); cv.px(nx - 1 + o, 3 + o, 'stone3')
    # a little moss in the corner of the right bracket
    K.moss(cv, random.Random(33), w - 19 + o, 8 + o, 5, 3)
    return K.outline(cv)


@remake('teaware_shelf', 'drop', 'Open shelf for teaware: worn dusty top, split front edge, three nailed brackets')
def teaware_shelf():
    return shelf_art()


# ---------------------------------------------------------------- what stands on the shelf
CELADON = ['jade0', 'jade1', 'jade2', 'jade3', 'jade4', 'jade5']


def teapot_celadon_art():
    """A celadon teapot: a round glossy body with a fine crackle in the glaze, a loop
    handle, a curved spout, a domed lid with a knob, the glaze pooling darker at the
    foot, one chip on the spout showing the grey body."""
    rng = random.Random(3310)
    W, H = 42, 28
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    cx = 19.0
    # handle: a loop on the left (behind the body)
    for k in range(40):
        a = math.radians(95 + k * 170 / 39)
        for th in (0.0, 0.8, 1.6):
            x = cx - 12 + math.cos(a) * (5.6 + th)
            y = 14.5 + math.sin(a) * (6.2 + th * 0.8)
            cv.px(int(round(x)), int(round(y)), ('jade3', 'jade2', 'jade1')[int(th / 0.8)] if a < math.radians(200)
                  else ('jade2', 'jade1', 'jade0')[int(th / 0.8)])
    # spout: a curved tube, rising from the lower right
    pts = [(cx + 11, 18), (cx + 15, 15), (cx + 18, 11), (cx + 20, 8)]
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        r0, r1 = 2.6 - i * 0.6, 2.0 - i * 0.6
        for k in range(8):
            t = k / 7
            x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
            r = r0 + (r1 - r0) * t
            for d in np.arange(-r, r + 0.01, 0.5):
                c = 'jade4' if d < -r * 0.3 else ('jade3' if d < r * 0.4 else 'jade1')
                cv.px(int(round(x + d * 0.7)), int(round(y + d * 0.7)), c)
    cv.px(int(cx + 20), 7, 'jade0'); cv.px(int(cx + 21), 7, 'jade1')
    cv.px(int(cx + 19), 8, 'stone3')                                            # chip on the spout's lip
    # body: a round belly
    hws = []
    cy_, rx_, ry_ = 16.2, 13.4, 9.6
    for y in range(7, 26):
        d = (y + 0.5 - cy_) / ry_
        hws.append(max(7.5 if y < cy_ else 0, rx_ * math.sqrt(max(0.0, 1 - d * d))))
    m, v, u = K.turned(H, W, cx, 7, hws)
    K.snap(cv, m, v, CELADON[1:], [0.2, 0.4, 0.62, 0.95])
    K.shift(cv, m & (yy > 23) & (u > -0.6), -1)                                 # the glaze pools at the foot
    cr = K.crackle(m & (v > 0.62) & (yy > 10) & (yy < 21) & (u < 0.1), rng, n=3, length=(3, 5), branch=0.3)
    K.shift(cv, cr, -1)
    for (x, y) in ((cx - 7, 11), (cx - 8, 12), (cx - 6, 10)):                    # a glossy window glint
        cv.px(int(x), y, 'jade5')
    cv.px(int(cx - 9), 15, 'jade4'); cv.px(int(cx - 9), 16, 'jade5')
    # lid and knob
    lid = K.ell(H, W, cx, 7.2, 7.4, 2.3)
    K.put(cv, lid, 'jade3'); K.put(cv, lid & (xx > cx + 2), 'jade2'); K.put(cv, lid & (xx < cx - 3), 'jade4')
    K.put(cv, K.ell(H, W, cx, 8.4, 7.6, 1.2) & ~K.ell(H, W, cx, 7.0, 7.4, 2.0), 'jade0')    # the seam
    km = K.ell(H, W, cx, 4.2, 2.2, 1.8)
    K.put(cv, km, 'jade3'); cv.px(int(cx - 1), 3, 'jade5'); cv.px(int(cx + 1), 5, 'jade1')
    return K.outline(cv)


def cup_stack_art():
    """Three handleless cups nested one in another, each with its painted band, the
    rims stepping up, a chip in the top one."""
    W, H = 20, 24
    cv = Canvas(W, H)
    bands = ('indigo2', 'red3', 'sky2')
    for i, (y_top, band) in enumerate(((13.5, bands[0]), (8.0, bands[1]), (2.6, bands[2]))):
        m, v, u = K.vessel(H, W, 10.0, y_top, y_top + 6.6 + (2.6 if i == 0 else 0), lambda t: 8.2 - 1.6 * t ** 1.5, 1.5)
        K.snap(cv, m, v, ['stone2', 'stone3', 'paper2', 'paper3', 'paper4'], [0.2, 0.42, 0.66, 0.9])
        yy, xx = K.grid(H, W)
        bnd = m & (np.abs(yy + 0.5 - (y_top + 3.2 + 1.2 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))) < 0.6)
        K.put(cv, bnd, band)
        K.shift(cv, bnd & (u > 0.35), -1)
        rimm = K.ell(H, W, 10.0, y_top, 8.2, 1.5)
        K.put(cv, rimm, 'paper4'); K.put(cv, rimm & (xx > 14), 'paper3')
        K.put(cv, K.ell(H, W, 10.2, y_top + 0.3, 6.8, 0.8), 'stone3' if i == 2 else 'paper1')
    cv.px(15, 2, None); cv.px(14, 2, 'stone2')                                    # a chip
    return K.outline(cv)


def honey_art():
    """An amber-glazed honey pot with a paper label tied on with string, a wooden
    dipper standing in the notch of its lid, and a drip of honey down the side."""
    W, H = 26, 28
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    amber = ['gold0', 'copper2', 'gold1', 'gold2', 'gold3']
    cx = 12.5
    hws = []
    cy_, rx_, ry_ = 17.5, 10.6, 9.0
    for y in range(9, 27):
        d = (y + 0.5 - cy_) / ry_
        hws.append(max(6.0 if y < cy_ else 0, rx_ * math.sqrt(max(0.0, 1 - d * d))))
    m, v, u = K.turned(H, W, cx, 9, hws)
    K.snap(cv, m, v, amber, [0.26, 0.44, 0.66, 0.92])
    for (x, y) in ((6, 13), (7, 12), (6, 14)):
        cv.px(x, y, 'gold4')
    # lid with a notch, the dipper standing in it
    lid = K.ell(H, W, cx, 9.2, 6.8, 2.0)
    K.put(cv, lid, 'gold2'); K.put(cv, lid & (xx < cx - 2), 'gold3'); K.put(cv, lid & (xx > cx + 3), 'copper2')
    for y in range(0, 10):                                                     # dipper handle
        x = 16 - y * 0.35
        cv.px(int(round(x)), y, 'wood4'); cv.px(int(round(x)) + 1, y, 'wood2')
    cv.px(17, 0, 'wood3'); cv.px(16, 0, 'wood5')
    cv.px(13, 9, 'copper0'); cv.px(14, 9, 'copper0')                            # the notch
    # label band tied with string
    lab = m & (yy >= 15) & (yy <= 20) & (u > -0.6) & (u < 0.4)
    K.put(cv, lab, 'paper3'); K.put(cv, lab & (u > 0.15), 'paper2'); K.put(cv, lab & (yy == 15), 'paper4')
    K.put(cv, lab & ~K.sh(lab, -1, 0), 'paper1')
    for (x, y) in ((9, 17), (10, 17), (10, 18), (12, 17), (13, 18), (12, 18)):
        cv.px(x, y, 'wood1')                                                   # a rune for honey
    st = m & (np.abs(yy + 0.5 - (14.2 + 1.8 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))) < 0.5)
    K.put(cv, st, 'paper1')
    cv.px(int(cx + 7), 15, 'paper1'); cv.px(int(cx + 8), 16, 'paper2'); cv.px(int(cx + 8), 17, 'paper1')   # the knot's ends
    # a run of honey down the side
    for y in range(10, 15):
        cv.px(int(cx + 4), y, 'gold3' if y < 12 else 'gold2')
    cv.px(int(cx + 4), 15, 'gold4')
    return K.outline(cv)


def daruma_art():
    """A red papier-mache daruma: egg-shaped and lacquer-glossy, a white face with big
    round eyes - one painted in (a wish not yet granted), one still blank - heavy
    black brows, a grey beard brushed on the cheeks, gold on the belly, paint rubbed
    off at the base."""
    W, H = 24, 26
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    m = K.blob(H, W, [(12, 1.5), (18.5, 5), (21.5, 13), (20, 21), (12, 24.5), (4, 21), (2.5, 13), (5.5, 5)])
    v = K.dome(H, W, m, R=8)
    K.snap(cv, m, v, ['red0', 'red1', 'red2', 'red3', 'red4'], [0.3, 0.48, 0.68, 0.92])
    face = K.blob(H, W, [(12, 4.5), (17.5, 6.5), (18, 11), (12, 15), (6, 11), (6.5, 6.5)])
    K.put(cv, face, 'paper4'); K.put(cv, face & (xx > 15), 'paper3'); K.put(cv, face & (yy > 12), 'paper3')
    # the eyes: big white rounds, the left one painted in
    for ex in (9.2, 14.8):
        K.put(cv, K.ell(H, W, ex, 9.0, 2.3, 2.3), 'white')
    K.put(cv, K.ell(H, W, 9.2, 9.0, 1.4, 1.4), 'ink')
    cv.px(8, 8, 'stone3')
    # heavy brows, a beard of grey strokes
    for (x, y) in ((6, 6), (7, 5), (8, 5), (9, 5), (15, 5), (16, 5), (17, 5), (18, 6)):
        cv.px(x, y, 'ink')
    for (x, y) in ((7, 12), (8, 13), (16, 12), (15, 13), (10, 14), (13, 14), (11, 14), (12, 14)):
        cv.px(x, y, 'stone2')
    cv.px(12, 11, 'red3'); cv.px(11, 12, 'red2'); cv.px(12, 12, 'red2')     # the mouth
    # gold on the belly: a brushed character and a band
    for (x, y) in ((10, 17), (11, 17), (12, 17), (13, 17), (12, 16), (11, 18), (13, 18), (12, 19)):
        cv.px(x, y, 'gold3')
    cv.hline(5, 19, 21, 'gold2'); cv.hline(6, 18, 22, 'gold1')
    # lacquer gloss and the worn base
    cv.px(6, 3, 'red5'); cv.px(5, 4, 'red5'); cv.px(4, 6, 'red4'); cv.px(3, 8, 'red4')
    for (x, y) in ((9, 24), (10, 24), (14, 24), (7, 23)):
        cv.px(x, y, 'paper1')
    return K.outline(cv)


def tin_art():
    """A dark-lacquered tea tin with a gold band and a stamped rune, the lid's lip
    catching the light, scratches through to the bare metal on the edges."""
    W, H = 20, 24
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    m, v, u = K.vessel(H, W, 10.0, 5.5, 20.5, lambda t: 8.0, 1.6)
    K.snap(cv, m, v, ['wood0', 'wood1', 'wood2', 'wood3', 'wood4'], [0.26, 0.44, 0.66, 0.95])
    band = m & (yy >= 11) & (yy <= 15)
    K.snap(cv, band, v, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], [0.26, 0.44, 0.66, 0.92])
    K.put(cv, band & (yy == 11), 'gold3'); K.shift(cv, band & (yy == 15), -1)
    for (x, y) in ((8, 12), (9, 13), (10, 12), (11, 13), (9, 14), (11, 14)):
        cv.px(x, y, 'gold0')                                                   # the stamped rune
    # lid: a lip ring with a lit top
    lid_side = m & (yy <= 8)
    K.shift(cv, lid_side, 1)
    K.put(cv, m & (yy == 8), 'wood0')
    top = K.ell(H, W, 10.0, 5.5, 8.0, 1.6)
    K.put(cv, top, 'wood3'); K.put(cv, top & (xx < 8), 'wood4'); K.put(cv, K.ell(H, W, 10.4, 5.7, 5.5, 0.8), 'wood2')
    for (x, y) in ((3, 9), (3, 10), (16, 18), (5, 19)):
        cv.px(x, y, 'stone3')                                                  # bare metal on the edges
    for y in range(9, 20):
        if m[y, 5] and not band[y, 5]:
            cv.px(5, y, 'wood4')                                               # the highlight
    return K.outline(cv)


def bowls_art():
    """Two matcha bowls stacked: a grey stoneware bowl sitting in a brown one, their
    rims lit, the lower one's foot ring, a glaze drip."""
    W, H = 34, 18
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    m, v, u = K.vessel(H, W, 17.0, 8.6, 14.2, lambda t: 15.4 - 4.2 * t ** 1.6, 2.6)
    K.snap(cv, m, v, ['wood0', 'wood1', 'wood2', 'copper2', 'copper3'], [0.26, 0.44, 0.68, 0.95])
    K.put(cv, K.ell(H, W, 17.0, 8.6, 15.4, 2.6) & ~K.ell(H, W, 17.0, 8.8, 14.0, 1.8), 'copper3')
    fm = K.ell(H, W, 17.5, 15.8, 5.5, 1.2) & ~m
    K.put(cv, fm, 'wood1')
    m2, v2, u2 = K.vessel(H, W, 17.0, 3.4, 9.2, lambda t: 13.0 - 3.6 * t ** 1.6, 2.2)
    K.snap(cv, m2, v2, ['stone0', 'stone1', 'stone2', 'stone3', 'stone4'], [0.26, 0.44, 0.68, 0.95])
    rim2 = K.ell(H, W, 17.0, 3.4, 13.0, 2.2)
    K.put(cv, rim2, 'stone3'); K.put(cv, rim2 & (xx > 24), 'stone2')
    K.put(cv, K.ell(H, W, 17.2, 3.7, 11.4, 1.4), 'stone1'); K.put(cv, K.ell(H, W, 18.0, 4.0, 7.0, 0.8), 'stone0')
    for y in range(5, 9):
        cv.px(22, y, 'stone1')
    cv.px(22, 9, 'stone2')
    cv.px(7, 5, 'stone4'); cv.px(8, 5, 'stone4')
    return K.outline(cv)


def whisk_stand_art():
    """A chasen drying on its white ceramic kusenaoshi: the tines spread over the
    stand's dome, the handle standing up, the stand's foot."""
    W, H = 18, 26
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    # stand: a waisted white ceramic form under the whisk
    m, v, u = K.vessel(H, W, 9.0, 16.0, 23.0, lambda t: 3.6 + 2.0 * t ** 2, 1.2)
    K.snap(cv, m, v, ['stone2', 'stone3', 'paper3', 'paper4', 'white'], [0.24, 0.46, 0.7, 0.98])
    # tines spreading over it like a bell
    for y in range(7, 18):
        t = (y - 7) / 10
        hw = 2.4 + 5.6 * t ** 0.8
        for x in range(int(math.floor(9 - hw)), int(math.ceil(9 + hw))):
            uu = (x + 0.5 - 9) / hw
            if abs(uu) > 1:
                continue
            on = int((uu + 1) * 4.5) % 2 == 0
            c = ('paper4' if uu < -0.2 else 'paper3') if on else ('paper2' if uu < 0.3 else 'paper1')
            cv.px(x, y, c)
    for k in range(-4, 5):
        cv.px(int(9 + k * 1.6), 18, 'paper2' if k < 1 else 'paper1')
    # handle
    for y in range(0, 7):
        cv.px(7, y, 'paper4'); cv.px(8, y, 'paper3'); cv.px(9, y, 'paper2'); cv.px(10, y, 'paper1')
    cv.hline(7, 10, 3, 'paper1'); cv.px(7, 3, 'paper3')                     # the node
    cv.hline(6, 11, 6, 'ink'); cv.hline(6, 11, 7, 'wood1')                  # the binding
    return K.outline(cv)


def incense_box_art():
    """A small black lacquer box of incense: the lid propped open behind, sticks in
    green and red, gold and red inlay on the front, a worn corner."""
    W, H = 26, 14
    cv = Canvas(W, H)
    # sticks standing in the box
    for k, x in enumerate(range(5, 21, 2)):
        c = ('leaf2', 'red1', 'leaf1', 'red2')[k % 4]
        top = 1 + (k * 3) % 3
        for y in range(top, 6):
            cv.px(x, y, c)
        cv.px(x, top, ('leaf3', 'red2', 'leaf2', 'red3')[k % 4])
    # box: a top rim seen from above, the front face
    for x in range(1, 25):
        cv.px(x, 5, 'stone1'); cv.px(x, 6, 'ink1')
    for y in range(7, 13):
        for x in range(1, 25):
            cv.px(x, y, 'ink1')
    for x in range(1, 25):
        cv.px(x, 7, 'stone0'); cv.px(x, 12, 'ink')
    for y in range(5, 13):
        cv.px(1, y, 'stone1'); cv.px(24, y, 'ink')
    cv.px(2, 8, 'stone2'); cv.px(2, 9, 'stone1')
    # inlay: gold dots and a red flower
    for (x, y, c) in ((6, 9, 'gold3'), (7, 10, 'gold2'), (12, 9, 'gold3'), (13, 10, 'gold2'), (18, 9, 'red3'),
                      (17, 10, 'red3'), (19, 10, 'red3'), (18, 11, 'red2'), (18, 10, 'gold3')):
        cv.px(x, y, c)
    cv.px(24, 12, 'red1'); cv.px(23, 12, 'red0')                               # worn through at the corner
    return K.outline(cv)


SHELF3 = [('teapot_celadon', teapot_celadon_art, 'Celadon teapot with a fine crackle in its glaze and a chipped spout'),
          ('cup_stack', cup_stack_art, 'Three handleless cups nested, painted bands, a chip'),
          ('honey_pot', honey_art, 'Amber honey pot: a paper label tied on with string, a wooden dipper, a drip'),
          ('daruma_doll', daruma_art, 'Red daruma with one eye painted (a wish not yet granted)'),
          ('tin_gold_band', tin_art, 'Lacquered tea tin with a gold band and a stamped rune, worn to the metal'),
          ('matcha_bowls', bowls_art, 'Two matcha bowls stacked'),
          ('whisk_on_stand', whisk_stand_art, 'Chasen whisk drying on its white ceramic stand'),
          ('incense_box', incense_box_art, 'Little lacquer box of incense sticks')]
for _n, _fn, _d in SHELF3:
    remake(_n, 'contact', _d)(_fn)
