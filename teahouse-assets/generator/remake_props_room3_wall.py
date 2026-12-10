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
    prof = {0: ['wood5', 'wood4', 'wood4', 'wood4', 'wood3', 'wood2', 'wood1'],
            2: ['wood5', 'wood4', 'wood4', 'wood4', 'wood3', 'wood2', 'wood1'],
            1: ['wood2', 'wood3', 'wood4', 'wood4', 'wood4', 'wood5', 'wood3'],
            3: ['wood2', 'wood3', 'wood4', 'wood4', 'wood4', 'wood5', 'wood3']}
    for k in range(4):
        for i, c in enumerate(prof[k]):
            K.put(cv, fr & (member == k) & (dmin == i), c)
    face = fr & (dmin >= 1) & (dmin <= 3)
    for k, along in ((0, 'h'), (1, 'h'), (2, 'v'), (3, 'v')):
        grain_lines(cv, face & (member == k) & (dmin >= 2 if k in (0, 2) else dmin <= 3), along, rng,
                    'wood3', every=2, seg=(5, 26), gap=(3, 12), light='wood5' if k in (0, 2) else None)
    # a knot on the top member and the right member
    for (kx, ky) in ((70, y0 + 3), (x1 - 3, 40)):
        cv.px(kx, ky, 'wood2'); cv.px(kx + 1, ky, 'wood1'); cv.px(kx - 1, ky, 'wood3'); cv.px(kx + 2, ky, 'wood3')
    # mitre seams on the corner diagonals; the bottom-right joint has opened
    for (cx_, cy_, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        for k in range(1, fw - 1):
            cv.px(cx_ + sx * k, cy_ + sy * k, 'wood2')
    for k in range(1, fw):
        cv.px(x1 - k, y1 - k, 'wood0'); cv.px(x1 - k - 1, y1 - k, 'wood1')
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
    dens = 0.5 + 0.35 * (n1 - 0.5)
    for gy in range(y0 + fw, y1 - fw + 1, 2):
        for gx in range(x0 + fw + (gy % 4) // 2 * 2, x1 - fw + 1, 3):
            x = gx + rng.randint(0, 1)
            y = gy
            if not cork[y, x] or rng.random() > dens[y, x]:
                continue
            kind = rng.random()
            x2 = min(W - 1, x + 1)
            if kind < 0.42:
                cv.px(x, y, 'wood5')
                if cork[y, x2] and rng.random() < 0.5:
                    cv.px(x2, y, 'wood5')
            elif kind < 0.62:
                cv.px(x, y, 'gold1')
            elif kind < 0.92:
                cv.px(x, y, 'wood3')
                if cork[y, x2] and rng.random() < 0.4:
                    cv.px(x2, y, 'wood3')
            else:
                cv.px(x, y, 'wood6')
    # pale squares where the notes hung (the cork round them has darkened), pin holes at their tops
    for (nx, ny, nw, nh) in NOTE_SPOTS:
        sq = (xx >= x0 + nx) & (xx < x0 + nx + nw) & (yy >= y0 + ny + 2) & (yy < y0 + ny + nh) & cork
        base4 = sq & np.all(cv.a[..., :3] == np.array(PAL['wood4'], np.uint8), axis=-1)
        K.put(cv, base4, 'wood5')
        K.put(cv, sq & ~K.sh(sq, -1, 0) & (yy > y0 + ny + 3) & base4, 'wood4')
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
    K.moss(cv, random.Random(7), x0 + 1, y1 - 1, 15, 6, stalks=1)
    K.moss(cv, random.Random(8), x0 + 3, y1 - 6, 8, 4)
    K.moss(cv, random.Random(9), x1 - 16, y1 - 1, 15, 7, stalks=2)
    K.moss(cv, random.Random(10), x1 - 9, y1 - 7, 8, 5)
    return K.outline(cv, 2, 1)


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
    K.put(cv, m & ((xx + yy * 1.2) > (w + h * 1.2) * 0.78), ramp[max(0, lo - 1)])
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
        K.hand(cv, 2, y, name[:max(1, (w - 8) // 4)], 'wood1', rng, slant=0, gap=0, light='wood2')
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
            if m[y, x + j]:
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
