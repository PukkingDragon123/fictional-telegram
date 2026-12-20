"""The ledger's UI furniture, drawn to one system: crisp solid icons, cloth index tabs that carry
only an icon, identical specimen cards (and their blind-stamped locked state), the specimen plate
frame, the two-tone tea-leaf damask endpaper and its bookplate.

Everything here is flat-toned and hard-edged on purpose: two or three values per element, a single
light direction (top left), no dither noise, no wobble. Painted at native density by recipe_book.py.
"""
import math

import numpy as np

import recipe_book_paint as P
import recipe_book_fonts as F

TAB_W = 18


def _g(w, h):
    """Pixel-centre coordinates."""
    Y, X = np.mgrid[0:h, 0:w]
    return X + 0.5, Y + 0.5


def _lens(X, Y, p0, p1, wmax, bend=0.0, pw=0.85):
    """A leaf-like lens from p0 to p1 (half-width wmax), optionally bowed sideways."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    u = d / L
    n = np.array([-u[1], u[0]])
    rx, ry = X - p0[0], Y - p0[1]
    t = (rx * u[0] + ry * u[1]) / L
    s = rx * n[0] + ry * n[1] - bend * L * np.sin(np.pi * np.clip(t, 0, 1))
    w = wmax * np.sin(np.pi * np.clip(t, 0, 1)) ** pw
    return (t > 0) & (t < 1) & (np.abs(s) < w), t, s


def _seg(X, Y, p0, p1, w=0.55):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L2 = max(1e-6, d @ d)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1]) / L2, 0, 1)
    return np.hypot(X - p0[0] - t * d[0], Y - p0[1] - t * d[1]) < w


# ===================================================================================== icons
ICON_S = 13


def icon_mask(name, S=ICON_S):
    """Solid silhouettes on a 13 px grid, lit details cut out as negative space."""
    X, Y = _g(S, S)
    c = S / 2
    m = np.zeros((S, S), bool)
    if name == 'leaf':
        m, t, s = _lens(X, Y, (2.2, 10.8), (11.6, 1.4), 3.3, pw=0.8)
        m &= ~(_seg(X, Y, (3.6, 9.4), (9.6, 3.4), 0.5))
        m |= _seg(X, Y, (0.8, 12.2), (3.0, 10.0), 0.6)
    elif name == 'blossom':
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5
            m |= np.hypot(X - c - math.cos(a) * 3.4, Y - c - math.sin(a) * 3.4) < 2.55
        m &= ~(np.hypot(X - c, Y - c) < 1.5)
        m |= np.hypot(X - c, Y - c) < 0.75
    elif name == 'root':                       # the forest: a mushroom
        cap = (((X - c) / 5.9) ** 2 + ((Y - 6.2) / 5.0) ** 2 < 1) & (Y < 6.5)
        stem = (np.abs(X - c) < 1.6 + 0.25 * (Y > 10.5)) & (Y > 6.5) & (Y < 12.2)
        m = cap | stem
        m &= ~((Y > 5.4) & (Y < 6.6) & (np.abs(X - c) < 4.8))          # the gill line
        m &= ~((np.hypot(X - 4.6, Y - 3.6) < 0.8) | (np.hypot(X - 8.6, Y - 3.0) < 0.7))   # spots
    elif name == 'cup':
        body = (Y > 5) & (Y < 12) & (np.abs(X - c) < 4.6 - np.clip(Y - 9.2, 0, None) * 0.9)
        m = body
        m |= (Y > 11.4) & (Y < 12.6) & (np.abs(X - c) < 2.6)                         # foot
        m &= ~((Y > 5.0) & (Y < 6.1) & (np.abs(X - c) < 3.4))                       # the open mouth
        for sx in (-1.6, 1.4):
            m |= _seg(X, Y, (c + sx, 3.6), (c + sx - 0.9, 2.4), 0.5) | _seg(X, Y, (c + sx - 0.9, 2.4), (c + sx, 1.0), 0.5)
    elif name == 'quill':
        m, t, s = _lens(X, Y, (3.0, 10.0), (12.2, 0.8), 2.9, bend=0.06, pw=1.2)
        m &= ~(_seg(X, Y, (4.4, 8.6), (11.0, 2.0), 0.45))
        notch = (np.abs(t - 0.45) < 0.05) & (s > 0.6)
        m &= ~notch
        m |= _seg(X, Y, (0.8, 12.2), (4.2, 8.8), 0.6)
    elif name == 'clock':
        d = np.hypot(X - c, Y - c)
        m = (d < 5.6) & (d > 4.3)
        m |= _seg(X, Y, (c, c), (c, 3.0), 0.55) | _seg(X, Y, (c, c), (9.0, 7.6), 0.55)
    elif name == 'thermo':
        m = (np.hypot(X - c, Y - 9.9) < 2.7)
        m |= (np.abs(X - c) < 1.6) & (Y > 1.2) & (Y < 9)
        m &= ~((np.abs(X - c) < 0.6) & (Y > 2.0) & (Y < 6.0))
        for y in (3, 5, 7):
            m[y, int(c) + 2] = True
    elif name == 'flame':
        m = (np.hypot(X - c, Y - 8.6) < 3.6) | ((Y > 1.0) & (Y < 8.8) & (np.abs(X - c + 0.6 * np.sin((Y - 1) / 2.5)) < (Y - 1.0) * 0.46))
        m &= ~((np.hypot(X - c, Y - 9.4) < 1.7) | ((Y > 6.0) & (Y < 9.4) & (np.abs(X - c) < (Y - 6.0) * 0.5)))
    elif name == 'moon':
        m = (np.hypot(X - c, Y - c) < 5.0) & ~(np.hypot(X - c - 2.6, Y - c + 1.6) < 4.2)
    elif name == 'sun':
        d = np.hypot(X - c, Y - c)
        m = d < 2.7
        th = np.arctan2(Y - c, X - c)
        m |= (d > 4.0) & (d < 6.2) & (np.abs(np.sin(th * 4)) < 0.28)
    elif name == 'stone':                      # earth: a mountain with a snow line cut in
        m = (Y > 2.0) & (Y < 11.5) & (np.abs(X - 5.0) < (Y - 2.0) * 0.62)
        m |= (Y > 5.5) & (Y < 11.5) & (np.abs(X - 9.6) < (Y - 5.5) * 0.7)
        m &= ~((Y > 4.6) & (Y < 5.6) & (np.abs(X - 5.0) < 1.6))
    elif name == 'drop':
        m = (np.hypot(X - c, Y - 8.4) < 3.7) | ((Y > 1.2) & (Y < 8.4) & (np.abs(X - c) < (Y - 1.2) * 0.52))
        m &= ~((np.hypot(X - c + 1.3, Y - 8.6) < 1.0))
    elif name == 'arrow':
        m = _seg(X, Y, (1.5, c), (11.0, c), 0.55)
        m |= _seg(X, Y, (8.0, 3.6), (11.0, c), 0.55) | _seg(X, Y, (8.0, 9.4), (11.0, c), 0.55)
    elif name == 'plus':
        m = (np.abs(X - c) < 0.55) & (np.abs(Y - c) < 4.0) | (np.abs(Y - c) < 0.55) & (np.abs(X - c) < 4.0)
    elif name == 'seal':                        # a small seal disc for lists
        d = np.hypot(X - c, Y - c)
        m = d < 4.2
        m &= ~((d < 2.6) & (d > 1.7))
    elif name == 'ring':                        # its hollow counterpart
        d = np.hypot(X - c, Y - c)
        m = (d < 4.7) & (d > 3.1)
    else:
        raise KeyError(name)
    return m


def icon(name, col=None, S=ICON_S):
    col = col or P.C('sepia', 1)
    a = P.canvas(S, S)
    P.put(a, icon_mask(name, S), col)
    return a


# ===================================================================================== tabs
def tab(ramp, icon_name):
    """A cloth index tab glued round the fore-edge (x < 6 sits on the page): flat cloth in two
    tones (lit face, shaded underside), a stitched glue line, rounded outer corners, the section icon
    stamped in cream with a one-pixel debossed shadow. icon_name None = the plain back."""
    W, H = TAB_W + 6, 46
    X, Y = _g(W, H)
    a = P.canvas(W, H)
    cols = P.R(ramp)
    n = len(cols)
    base, lit, dark, deep = min(n - 2, 2), min(n - 1, 3), 1, 0
    m = (X > 0) & (Y > 0) & (Y < H)
    # rounded outer corners
    for cy in (2.5, H - 2.5):
        m &= ~((X > W - 2.5) & (np.abs(Y - cy) > 0) & (np.hypot(X - (W - 2.5), Y - cy) > 2.5) & ((Y < 2.5) | (Y > H - 2.5)))
    P.put(a, m, tuple(cols[base]))
    P.put(a, m & (X > 8) & (X < 11), tuple(cols[lit]))                 # the light along the fold
    P.put(a, m & (X > W - 3), tuple(cols[dark]))                       # the far edge turning away
    P.put(a, m & (X < 6), tuple(cols[dark]))                           # the glued flap on the page
    P.put(a, m & (Y > H - 3) & (X >= 6), tuple(cols[dark]))
    st = m & (np.abs(X - 7.5) < 0.6) & (np.floor(Y) % 3 == 1) & (Y > 3) & (Y < H - 3)
    P.put(a, st, tuple(cols[lit]))
    if icon_name:
        im = icon_mask(icon_name)
        ox, oy = 6 + (TAB_W - ICON_S) // 2 + 1, (H - ICON_S) // 2
        sub = np.zeros((H, W), bool)
        sub[oy:oy + ICON_S, ox:ox + ICON_S] = im
        P.put(a, P.shift(sub, 1, 1) & ~sub & m, tuple(cols[deep]))
        P.put(a, sub & m, P.C('parch', 7))
    # outline: darkest tone round the outside
    e = m & ~P.erode(m, 1)
    P.put(a, e & (X > 1), tuple(cols[deep]))
    return a


# ===================================================================================== cards
CARD_W, CARD_H = 98, 106
CARD_BG = P.C('parch', 6)
WIN_BG = P.C('parch', 5)
THUMB_BG = WIN_BG


def card(locked=False):
    """The specimen card: cream board with a crisp bevelled window, four identical corner mounts and a
    caption band. Returns (rgba, window (x, y, w, h))."""
    w, h = CARD_W, CARD_H
    X, Y = _g(w, h)
    a = P.canvas(w, h)
    m = np.ones((h, w), bool)
    P.put(a, m, CARD_BG)
    wx, wy, ww, wh = 7, 7, w - 14, h - 28                     # window 84 x 78
    win = (X > wx) & (X < wx + ww) & (Y > wy) & (Y < wy + wh)
    P.put(a, win, WIN_BG)
    # bevel: the window is cut into the board, so its top/left wall is in shadow
    P.put(a, win & ((X < wx + 1) | (Y < wy + 1)), P.C('parch', 3))
    P.put(a, win & ((X < wx + 2) | (Y < wy + 2)) & ~((X < wx + 1) | (Y < wy + 1)), P.C('parch', 4))
    frame = ((np.abs(X - (wx - 2)) < 0.5) | (np.abs(X - (wx + ww + 2)) < 0.5)) & (Y > wy - 3) & (Y < wy + wh + 3)
    frame |= ((np.abs(Y - (wy - 2)) < 0.5) | (np.abs(Y - (wy + wh + 2)) < 0.5)) & (X > wx - 3) & (X < wx + ww + 3)
    P.put(a, frame, P.C('sepia', 4))
    # four identical corner mounts
    for (cx, cy, sx, sy) in ((wx, wy, 1, 1), (wx + ww, wy, -1, 1), (wx, wy + wh, 1, -1), (wx + ww, wy + wh, -1, -1)):
        tri = ((X - cx) * sx > -0.5) & ((Y - cy) * sy > -0.5) & (((X - cx) * sx + (Y - cy) * sy) < 6.5)
        P.put(a, tri, P.C('brass', 4))
        P.put(a, tri & ((((X - cx) * sx + (Y - cy) * sy) > 5)), P.C('brass', 3))
    # caption band rule
    P.put(a, (np.abs(Y - (h - 19)) < 0.5) & (X > 12) & (X < w - 12), P.C('parch', 4))
    # board edge: lit top/left, shadowed bottom/right
    P.put(a, (X < 1) | (Y < 1), P.C('parch', 7))
    P.put(a, (X > w - 1) | (Y > h - 1), P.C('parch', 3))
    a[0, 0, 3] = a[0, w - 1, 3] = a[h - 1, 0, 3] = a[h - 1, w - 1, 3] = 0
    return a, (wx, wy, ww, wh)


def deboss(art, bg=WIN_BG, mark=True, qy=None):
    """The locked entry: the specimen's silhouette blind-stamped into the window (no ink), a neat
    question mark stamped in the middle. Same size as art; only the stamped pixels are opaque."""
    h, w = art.shape[:2]
    sil = art[..., 3] == 255
    sil = P.erode(P.dilate(sil, 1), 1)                       # close pinholes; a stamp has no lace
    out = P.canvas(w, h)
    base = P.step_rgb(tuple(bg), -1)
    P.put(out, sil, base)
    P.put(out, P.edge_dir(sil, -1, 0) | P.edge_dir(sil, 0, -1), P.step_rgb(tuple(bg), -3))
    P.put(out, P.edge_dir(sil, 1, 0) | P.edge_dir(sil, 0, 1), P.step_rgb(tuple(bg), 1))
    # the paper outside the stamp is pushed up a hair at the lower right
    if mark:
        q = '?'
        gw = F.width(F.DISPLAY, q)
        qm = np.zeros((h, w), bool)
        tmp = P.canvas(w, h)
        F.render(tmp, (w - gw) // 2, (h - F.DISPLAY_H) // 2 if qy is None else qy, q, (255, 255, 255), F.DISPLAY)
        qm = P.alpha(tmp)
        P.put(out, P.shift(qm, 1, 1) & ~qm, P.step_rgb(tuple(bg), 1) if not sil.any() else P.step_rgb(tuple(bg), 0))
        P.put(out, qm, P.step_rgb(tuple(bg), -4))
    return out


# ===================================================================================== plate frame
def plate_frame(w=176, h=186):
    """The specimen plate's mount: smooth card, a double rule (heavy outside, hairline inside) with
    small corner squares, and a caption band under the picture."""
    X, Y = _g(w, h)
    a = P.canvas(w, h)
    m = np.ones((h, w), bool)
    P.put(a, m, P.C('parch', 6))
    ink, hair = P.C('sepia', 2), P.C('sepia', 4)
    for ins, col in ((5, ink), (7, hair)):
        r = (((np.abs(X - (ins + 0.5)) < 0.5) | (np.abs(X - (w - ins - 0.5)) < 0.5)) & (Y > ins) & (Y < h - ins)) | \
            (((np.abs(Y - (ins + 0.5)) < 0.5) | (np.abs(Y - (h - ins - 0.5)) < 0.5)) & (X > ins) & (X < w - ins))
        P.put(a, r, col)
    for (cx, cy) in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
        sq = (np.abs(X - (cx + 0.5)) < 1.6) & (np.abs(Y - (cy + 0.5)) < 1.6)
        P.put(a, sq, ink)
        P.put(a, (np.abs(X - (cx + 0.5)) < 0.6) & (np.abs(Y - (cy + 0.5)) < 0.6), P.C('rubric', 2))
    # caption band
    P.put(a, (np.abs(Y - (h - 24.5)) < 0.5) & (X > 12) & (X < w - 12), P.C('parch', 4))
    P.put(a, (X < 1) | (Y < 1), P.C('parch', 7))
    P.put(a, (X > w - 1) | (Y > h - 1), P.C('parch', 3))
    a[0, 0, 3] = a[0, w - 1, 3] = a[h - 1, 0, 3] = a[h - 1, w - 1, 3] = 0
    return a


# ===================================================================================== endpaper
def damask(W, H, ramp='indigo', lo=1):
    """Two-tone tea-leaf damask: an ogee trellis with a tea shoot (two leaves and a bud) in every
    cell and a small four-petal rosette where the trellis meets; one ground colour, one figure
    colour, a third value only for the leaf veins."""
    X, Y = _g(W, H)
    TW, TH = 32, 42
    tx = np.mod(X, TW)
    ty = np.mod(Y, TH)
    col = np.floor(X / TW).astype(int)
    ty = np.mod(ty + (col % 2) * TH / 2, TH)                  # half-drop repeat
    fig = np.zeros((H, W), bool)
    # ogee trellis
    half = (TW / 2 - 1.5) * np.sin(np.pi * ty / TH) ** 1.1
    fig |= np.abs(np.abs(tx - TW / 2) - half) < 0.55
    # rosettes where the trellis pinches
    for py in (0.0, TH):
        d = np.hypot(tx - TW / 2, ty - py)
        th = np.arctan2(ty - py, tx - TW / 2)
        fig |= (d < 1.6 + 1.6 * np.abs(np.cos(2 * th))) & (d < 3.4)
    # the tea shoot in the cell
    cx, base = TW / 2, TH * 0.74
    l1, t1, s1 = _lens(tx, ty, (cx - 0.5, base), (cx - 8.5, TH * 0.36), 3.1, bend=-0.08)
    l2, t2, s2 = _lens(tx, ty, (cx + 0.5, base), (cx + 8.5, TH * 0.36), 3.1, bend=0.08)
    bud, _, _ = _lens(tx, ty, (cx, base - 2), (cx, TH * 0.24), 1.8, pw=0.7)
    stem = (np.abs(tx - cx) < 0.55) & (ty > base - 2) & (ty < base + 4)
    leaves = l1 | l2
    fig |= leaves | bud | stem
    vein = (l1 & (np.abs(s1) < 0.5) & (t1 > 0.12) & (t1 < 0.85)) | (l2 & (np.abs(s2) < 0.5) & (t2 > 0.12) & (t2 < 0.85))
    a = P.canvas(W, H)
    cols = P.R(ramp)
    P.put(a, np.ones((H, W), bool), tuple(cols[lo]))
    P.put(a, fig, tuple(cols[lo + 1]))
    P.put(a, vein, tuple(cols[lo]))
    return a


def bookplate(a, cx, cy, pw=124, ph=84):
    """Ex libris label: smooth cream paper with a cast shadow, double rule with corner squares, the
    words centred on a shared axis."""
    H, W = a.shape[:2]
    x0, y0 = cx - pw // 2, cy - ph // 2
    sh = np.zeros((H, W), bool)
    sh[y0 + 2:y0 + ph + 2, x0 + 2:x0 + pw + 2] = True
    P.shift_ramp(a, sh, -2)
    lab = plate_frame(pw, ph)
    # no caption band on the bookplate
    X, Y = _g(pw, ph)
    P.put(lab, (np.abs(Y - (ph - 24.5)) < 0.5) & (X > 12) & (X < pw - 12), P.C('parch', 6))
    P.paste(a, lab, x0, y0)
    ink, red = P.C('sepia', 1), P.C('rubric', 2)
    t = 'EX LIBRIS'
    F.render(a, cx - F.width(F.DISPLAY, t, 2) // 2, y0 + 16, t, red, F.DISPLAY, 2)
    # ornament rule
    for x in range(cx - 18, cx + 19):
        if abs(x - cx) > 3:
            a[y0 + 36, x, :3] = P.C('sepia', 3)
    for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
        a[y0 + 36 + dy, cx + dx, :3] = red
    for i, s in enumerate(['The Tea Master', 'of the Old Teahouse']):
        F.render(a, cx - F.width(F.BODY, s) // 2, y0 + 46 + i * 11, s, ink)


# ===================================================================================== title emblem
def emblem(W=120):
    """The teahouse device for the title page, printed in two flat inks: a double roundel (ink ring,
    red hairline), an iron kettle in solid ink with its lid line and highlight cut out of it, and a tea
    leaf rising from the spout in red with its midrib cut out. No tints, no dither."""
    H = W
    X, Y = _g(W, H)
    cx = cy = W / 2
    rr = W * 0.4
    d = np.hypot(X - cx, Y - cy)
    a = P.canvas(W, H)
    ink, red = P.C('sepia', 1), P.C('rubric', 2)
    P.put(a, (d > rr - 2.2) & (d < rr), ink)
    P.put(a, (d > rr - 5.2) & (d < rr - 4.2), red)
    P.put(a, (d > rr - 8.2) & (d < rr - 7.4), ink)
    kx, ky = cx - 3, cy + 7
    body = ((X - kx) / 17.0) ** 2 + ((Y - ky) / 13.0) ** 2 <= 1
    lid = (np.abs(Y - (ky - 12.5)) < 1.6) & (np.abs(X - kx) < 9)
    knob = np.hypot(X - kx, Y - (ky - 15.5)) < 2.2
    sp_m, _, _ = P.tube(W, H, [(kx + 13, ky - 2), (kx + 19, ky - 5), (kx + 23, ky - 10)], 2.4, 1.3)
    hb = P.bez((kx - 13, ky - 8), (kx - 12, ky - 30), (kx + 12, ky - 30), (kx + 13, ky - 8), n=80)
    hm, _, _ = P.tube(W, H, hb, 1.1)
    kettle = body | lid | knob | sp_m | hm
    P.put(a, kettle, ink)
    # negative space: the lid seam, a highlight arc on the shoulder, a row of hobnails
    seam = body & (np.abs(Y - (ky - 6.5)) < 0.55) & (np.abs(X - kx) < 13)
    hl = body & (np.abs(np.hypot((X - kx + 4) / 12.0, (Y - ky + 2) / 9.0) - 1) < 0.07) & (X < kx - 2) & (Y < ky)
    hob = np.zeros((H, W), bool)
    for k in range(-2, 3):
        hob |= np.hypot(X - (kx + k * 5.2), Y - (ky + 0.5)) < 0.9
    P.put(a, seam | hl | hob, P.C('parch', 6))
    a[seam | hl | hob, 3] = 0
    # the leaf rising from the spout
    lb = P.bez((kx + 23, ky - 11), (kx + 30, ky - 22), (kx + 18, ky - 30), (kx + 22, ky - 40), n=90)
    leaf = np.zeros((H, W), bool)
    for i, (px, py) in enumerate(lb):
        t = i / (len(lb) - 1)
        wdt = 5.2 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8
        leaf |= np.hypot(X - px, Y - py) < max(0.4, wdt)
    P.put(a, leaf, red)
    rib = P.stroke(W, H, lb[8:-8], 1) & leaf
    a[rib, 3] = 0
    # the ground line
    P.put(a, (np.abs(Y - (ky + 16)) < 0.55) & (np.abs(X - kx) < 21), ink)
    for sx in (kx - 25, kx + 25):
        lz = (np.abs(X - sx) + np.abs(Y - (ky + 16)) < 2.1)
        P.put(a, lz, red)
    return a
