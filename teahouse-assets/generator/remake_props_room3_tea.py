"""Remade room-3 counter props: the tea set (kyusu, chawan, chasen, natsume,
chashaku, the indigo runner), the yunomi and their tray, the incense burner, the
candle, the keeper's journal and its drawer.

Same sizes as the pack. Each piece is turned or modelled with one light from the
upper left (lit side, core shadow, reflected light off the counter on the far
rim), then finished by hand: glaze runs and crackle, throwing ribs that bow with
the ellipse, chips and repairs, stains, worn lacquer."""
import math
import random
import numpy as np
from pixel import Canvas, PAL
import remake_props_room3_kit as K
from remake_props_room3 import remake

GLAZE = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4', 'white']
CLAY = ['copper0', 'copper1', 'copper2', 'copper3', 'copper4']
RAKU = ['ink', 'ink1', 'stone0', 'stone1', 'stone2', 'stone3']
TEA = {
    'matcha': ['leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'],
    'hojicha': ['wood0', 'wood1', 'wood2', 'wood3', 'copper2'],
    'sencha': ['leaf2', 'leaf3', 'gold2', 'gold3', 'gold4'],
    'water': ['sky1', 'sky2', 'sky3', 'sky4', 'white'],
}


# ---------------------------------------------------------------- yunomi
GLAZE_W = ['stone2', 'stone3', 'paper2', 'paper3', 'paper4', 'white']       # cool shadow, warm cream light


def rim(cv, cx, cy, rx, ry, ramp, kind='tea', depth=1.6, lip=('paper4', 'paper3', 'stone3', 'paper2'),
        wall=('stone2', 'stone3', 'paper2'), thick=1.5):
    """A vessel's mouth seen from above: a thick lip (lit at the near left, turning
    away at the right), the inner wall at the back (in shade on the left, lit on the
    right where it faces the light), and the liquid `depth` px down."""
    h, w = cv.a.shape[:2]
    yy, xx = K.grid(h, w)
    X, Y = xx + 0.5 - cx, yy + 0.5 - cy
    outer = K.ell(h, w, cx, cy, rx, ry)
    inner = K.ell(h, w, cx, cy + 0.2, rx - thick, ry - thick * 0.5)
    lipm = outer & ~inner
    K.put(cv, lipm, lip[1])
    K.put(cv, lipm & (Y > 0) & (X < rx * 0.25), lip[0])                          # near lip, lit
    K.put(cv, lipm & (Y > -0.5) & (X > rx * 0.55), lip[2])                       # turning away
    K.put(cv, lipm & (Y < -ry * 0.55) & (X > -rx * 0.5), lip[0])                 # far lip top, catches the light
    # inside
    K.put(cv, inner, wall[0])
    K.put(cv, inner & (X > rx * 0.2), wall[1])
    K.put(cv, inner & (X > rx * 0.55), wall[2])
    if ramp is None:
        return inner
    liq = inner & K.ell(h, w, cx, cy + depth, rx - thick, ry - thick * 0.5)
    K.put(cv, liq, ramp[2])
    K.put(cv, liq & (X < -rx * 0.15) & (Y < depth - 0.2), ramp[1])               # the back wall's shade on it
    K.put(cv, liq & (Y > depth + 0.6) & (X > -rx * 0.3), ramp[3])
    men = liq & ~K.sh(liq, 0, -1) & ~K.sh(~inner, 0, -1)
    K.put(cv, liq & K.sh(~liq & inner, 0, 1), ramp[1])                            # meniscus under the back wall
    gx, gy = int(round(cx - rx * 0.32)), int(round(cy + depth + 0.4))
    for k, c in ((0, ramp[4]), (1, ramp[4]), (3, ramp[3])):
        if liq[gy, gx + k]:
            cv.px(gx + k, gy, c)
    if kind == 'matcha':
        froth = liq & K.ell(h, w, cx + 0.3, cy + depth + 0.3, rx - thick - 1.2, ry - thick * 0.5 - 0.6)
        K.put(cv, froth, ramp[3])
        for (dx, dy, c) in ((-2, 0, ramp[4]), (1, 1, ramp[4]), (3, 0, ramp[4]), (-4, 1, ramp[2]), (5, 1, ramp[2])):
            if froth[int(cy + depth + dy), int(cx + dx)]:
                cv.px(int(cx + dx), int(cy + depth + dy), c)
    elif kind == 'water':
        if liq[gy, gx + 4]:
            cv.px(gx + 4, gy, 'white')
        if liq[gy + 1, gx + 7]:
            cv.px(gx + 7, gy + 1, ramp[3])
    else:
        lx, ly = int(cx + 3), int(cy + depth + 1)
        if liq[ly, lx] and liq[ly, lx + 1]:
            cv.px(lx, ly, ramp[0]); cv.px(lx + 1, ly, ramp[0]); cv.px(lx + 1, ly - 1, ramp[1])   # a leaf turning
    return inner


def yunomi_art(kind='matcha', seed=0):
    """Tall, slightly barrelled cup with throwing ribs: a cream glaze dipped three
    quarters down, running in drips over the toasted clay foot."""
    rng = random.Random(400 + seed)
    W, H = 24, 32
    cv = Canvas(W, H)
    cx, ytop, ybot, ry = 12.0, 5.8, 26.2, 3.9
    hw = lambda t: 9.7 + 0.5 * math.sin(math.pi * min(1, t * 1.05)) - 1.0 * max(0, t - 0.88) / 0.12
    m, v, u = K.vessel(H, W, cx, ytop, ybot, hw, ry * 0.62)
    yy, xx = K.grid(H, W)
    # glaze: dipped, its lower edge wavering, three drips hanging lower with a bead at the end
    gline = 21.6 + 0.6 * np.sin(xx * 0.55 + seed * 1.7)
    drips = [(-6.0 + seed % 3, 3.0), (0.5 + seed % 2, 2.0), (5.0 - seed % 2, 3.5)]
    bead = np.zeros((H, W), bool)
    for (dx, ln) in drips:
        dxc = xx + 0.5 - (cx + dx)
        inrun = np.abs(dxc) < 1.0
        gline = np.where(inrun, gline + ln, gline)
        by = int(round(21.6 + ln + 0.6 * math.sin((cx + dx) * 0.55 + seed * 1.7)))
        bx = int(cx + dx)
        bead[by - 1, bx] = True
    glazed = m & (yy + 0.5 < gline)
    clay = m & ~glazed
    K.snap(cv, glazed, v, GLAZE_W, [0.17, 0.38, 0.6, 0.83, 1.3])
    K.snap(cv, clay, v, CLAY, [0.32, 0.5, 0.74, 1.3])
    # the glaze is thick: its edge rolls over, lit above, a shadow on the clay under it
    gl_edge = glazed & ~K.sh(glazed, 0, -1)
    K.shift(cv, (gl_edge | (bead & glazed)) & (u < 0.35), 1)
    K.shift(cv, K.sh(gl_edge, 0, 1) & clay, -1)
    # throwing ribs: grooves bowing down with the ellipse, a lit ridge under each
    for yr in (10.6, 14.6, 18.6):
        bow = yr + 1.6 * np.sqrt(np.clip(1 - u ** 2, 0, 1))
        groove = m & (np.abs(yy + 0.5 - bow) < 0.5) & (u > -0.92) & (u < 0.7)
        K.shift(cv, groove, -1)
        K.shift(cv, K.sh(groove, 0, 1) & m & ~groove & (u < 0.25) & (u > -0.85), 1)
    # a fine crackle on the lit side
    cr = K.crackle(glazed & (v > 0.7) & (yy > 9) & (u < -0.1), rng, n=2, length=(3, 5), branch=0.2)
    K.shift(cv, cr, -1)
    # glossy highlight down the lit side, broken by the ribs
    hx = int(round(cx - 5.6))
    for y in range(9, 21):
        if glazed[y, hx] and cv.get(hx, y)[:3] != tuple(PAL['stone3']):
            cv.px(hx, y, 'white')
    for y in (12, 13, 16):
        if glazed[y, hx + 1]:
            cv.px(hx + 1, y, 'white')
    # foot: a band of shadow where it tucks in, a chip
    foot = m & (yy + 0.5 > ybot + 0.3)
    K.shift(cv, foot & (u > -0.6), -1)
    if seed % 2 == 0:
        cv.px(int(cx + 5), int(ybot + 2), None)
        cv.px(int(cx + 4), int(ybot + 2), 'copper1')
    rim(cv, cx, ytop, hw(0) + 0.3, ry, TEA[kind], kind, depth=0.9, thick=1.3)
    return K.outline(cv, 2, 1)


for _i, _t in enumerate(('matcha', 'hojicha', 'sencha', 'water')):
    def _mk(t=_t, i=_i):
        return yunomi_art(t, i)
    remake(f'yunomi_{_t}', 'contact', f'Ribbed yunomi cup of {_t}: a cream glaze dipped over the toasted clay foot, '
           f'drips, iron spots and a fine crackle (single, for dragging)')(_mk)


# ---------------------------------------------------------------- chawan
def chawan_art():
    """Black raku bowl, a hand-pinched rim, thick glossy glaze with a run and a soft
    kiln flush, the unglazed foot, an old crack mended with gold, frothy matcha."""
    rng = random.Random(3366)
    W, H = 44, 30
    cv = Canvas(W, H)
    cx, ytop, ybot, ry = 22.0, 8.2, 21.6, 5.6
    hw = lambda t: 19.4 - 3.4 * t ** 1.8 + 0.3 * math.sin(t * 7 + 1)
    yy, xx = K.grid(H, W)
    # foot ring (kodai): a short unglazed cylinder set in under the bowl
    fm, fv, fu = K.vessel(H, W, cx + 0.5, ybot + 1.0, ybot + 4.2, lambda t: 7.6 - 0.4 * t, 2.2)
    K.snap(cv, fm, fv, ['copper0', 'copper1', 'copper2', 'copper3'], [0.3, 0.52, 0.8])
    m, v, u = K.vessel(H, W, cx, ytop, ybot, hw, ry * 0.8)
    K.snap(cv, m, v, RAKU, [0.22, 0.36, 0.55, 0.78, 1.25])
    # a faint kiln flush low on the lit side (copper red bleeding into the black)
    fl = m & K.ell(H, W, cx - 12.5, ybot - 0.6, 4.0, 1.8) & (v > 0.45)
    K.put(cv, fl, 'red0')
    K.put(cv, fl & K.ell(H, W, cx - 12.8, ybot - 0.4, 2.0, 1.0), 'red1')
    # the glaze is thick and stops short of the foot in a rolled edge
    bottom = m & ~K.sh(m, 0, -1)
    K.shift(cv, K.sh(bottom, 0, -1) & (u < 0.2), 1)
    # glaze run: a drip with a glassy bead at its end, on the shadow side
    rx_ = int(cx + 11)
    for y in range(int(ytop + 4), int(ytop + 12)):
        cv.px(rx_, y, 'ink1'); cv.px(rx_ - 1, y, 'stone0')
    cv.px(rx_ - 1, int(ytop + 12), 'stone1'); cv.px(rx_, int(ytop + 12), 'stone0'); cv.px(rx_ - 1, int(ytop + 13), 'stone0')
    cv.px(rx_ - 1, int(ytop + 11), 'stone2')
    # wet highlight: the window caught in the black glaze, following the wall's curve
    for y in range(int(ytop + 4), int(ybot - 1)):
        x = int(round(cx - 12.6 + (y - ytop) * 0.16))
        if m[y, x]:
            cv.px(x, y, 'cloud1' if y < ytop + 9 else 'stone3')
            if y < ytop + 7 and m[y, x + 1]:
                cv.px(x + 1, y, 'stone3')
    cv.px(int(cx - 9), int(ytop + 5), 'stone3'); cv.px(int(cx - 9), int(ytop + 6), 'stone2')
    # pinholes in the raku glaze, lit lip below each
    for (px_, py_) in ((17, 16), (26, 13), (12, 13), (29, 18)):
        if m[py_, px_]:
            cv.px(px_, py_, 'ink')
            if m[py_ + 1, px_]:
                cv.px(px_, py_ + 1, 'stone2' if v[py_, px_] > 0.55 else 'stone0')
    # kintsugi: an old crack from the rim mended with gold
    crack = [(28, 11), (28, 12), (29, 13), (29, 14), (28, 15), (28, 16), (29, 17), (30, 18), (30, 19), (29, 20)]
    for i, (px_, py_) in enumerate(crack):
        cv.px(px_, py_, 'gold3' if i % 3 == 0 else 'gold2')
    cv.px(29, 13, 'gold4'); cv.px(30, 18, 'gold4'); cv.px(27, 15, 'gold1'); cv.px(26, 15, 'gold1')
    # rim: pinched by hand, thick, the near lip catching the light
    rx = hw(0) + 0.2
    X, Y = xx + 0.5 - cx, yy + 0.5 - ytop
    wav = 0.5 * np.sin(X / rx * 5.0 + 1.3)
    outer = K.ell(H, W, cx, ytop, rx, ry) & (Y < ry * np.sqrt(np.clip(1 - (X / rx) ** 2, 0, 1)) + wav * 0.6)
    inner = K.ell(H, W, cx, ytop + 0.3, rx - 2.0, ry - 1.4)
    lip = outer & ~inner
    K.put(cv, lip, 'stone1')
    K.put(cv, lip & (Y > 0) & (X < rx * 0.3), 'stone2')
    K.put(cv, lip & (Y > 0.6) & (X < -rx * 0.2) & (X > -rx * 0.85), 'stone3')
    K.put(cv, lip & (Y > 0) & (X > rx * 0.62), 'stone0')
    K.put(cv, lip & (Y < -ry * 0.5), 'stone2')                                  # far lip, lit from above
    K.put(cv, lip & (Y < -ry * 0.5) & (X > rx * 0.3), 'stone1')
    # inside: the inner wall (dark at the left, lit at the right where it faces the light)
    K.put(cv, inner, 'ink1')
    K.put(cv, inner & (X > rx * 0.15), 'stone0')
    K.put(cv, inner & (X > rx * 0.6), 'stone1')
    tea = inner & K.ell(H, W, cx + 0.2, ytop + 1.3, rx - 2.2, ry - 1.6)
    K.put(cv, tea, 'leaf3')
    K.put(cv, tea & (Y < 0.6) & (X < rx * 0.2), 'leaf2')
    K.put(cv, tea & K.sh(inner & ~tea, 0, 1), 'leaf1')
    froth = tea & K.ell(H, W, cx + 0.2, ytop + 1.9, rx - 4.4, ry - 2.5)
    K.put(cv, froth, 'leaf4')
    K.put(cv, froth & K.ell(H, W, cx - 3.0, ytop + 2.0, 7.0, 1.3), 'leaf5')
    for (dx, dy, c) in ((-10, 1, 'leaf5'), (-7, 2, 'paper4'), (4, 1, 'leaf5'), (7, 2, 'leaf5'), (0, 3, 'leaf3'),
                        (10, 1, 'leaf4'), (-13, 1, 'leaf4'), (2, 2, 'leaf3'), (12, 2, 'leaf3')):
        y_, x_ = int(ytop + dy), int(cx + dx)
        if tea[y_, x_]:
            cv.px(x_, y_, c)
    for k in range(10):                                                        # the whisk's swirl
        a = 0.3 + k * 0.45
        x, y = cx + 0.5 + math.cos(a) * (1.5 + k * 0.75), ytop + 2.2 + math.sin(a) * (0.4 + k * 0.16)
        if froth[int(y), int(x)]:
            cv.px(int(x), int(y), 'leaf3')
    return K.outline(cv, 2, 1)


@remake('chawan_matcha', 'contact', 'Black raku tea bowl of frothy matcha: hand-pinched rim, glossy glaze with a run, '
        'pinholes, a soft kiln flush and an old crack mended with gold')
def chawan():
    return chawan_art()


# ---------------------------------------------------------------- kyusu
def _tube(h, w, p0, p1, r0, r1, n=24):
    """A tapered tube from p0 to p1 (radii r0 -> r1): mask, light value, and the
    across-coordinate s (-1 top/left side .. 1 bottom/right side)."""
    yy, xx = K.grid(h, w)
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = -ty, tx                                    # across the tube
    if ny < 0:
        nx, ny = -nx, -ny                               # s grows downward
    X, Y = xx + 0.5 - x0, yy + 0.5 - y0
    t = np.clip((X * tx + Y * ty) / L, -0.02, 1.02)
    s = X * nx + Y * ny
    r = r0 + (r1 - r0) * np.clip(t, 0, 1)
    along = (X * tx + Y * ty)
    m = (np.abs(s) <= r) & (along >= -0.2) & (along <= L + 0.2)
    u = np.clip(s / np.maximum(r, 0.3), -1, 1)
    nz = np.sqrt(1 - u * u)
    N = np.stack([u * nx, u * ny, nz], -1)
    d = np.clip((N @ K.LIGHT + 0.4) / 1.4, 0, 1)
    return m, 0.1 + 0.95 * d, u


def kyusu_art():
    """Tokoname red-clay kyusu: a squat burnished belly, a carved line round the
    shoulder, a short spout, the straight side handle with its open end, a shallow
    lid with a chipped edge, tied to the handle with a cord so it can't fall."""
    W, H = 62, 44
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    cx = 31.0
    clay = ['copper0', 'copper1', 'copper2', 'copper3', 'copper4']
    # side handle (behind the body's left edge): a hollow tapered tube, open at its end
    hm, hv, hu = _tube(H, W, (16, 25.5), (3.2, 17.5), 3.1, 3.6)
    K.snap(cv, hm, hv, clay[:4], [0.3, 0.55, 0.78])
    K.put(cv, hm & (hu < -0.55) & (hv > 0.6), 'copper4')
    end = K.ell(H, W, 3.4, 17.6, 1.9, 3.3)
    K.put(cv, end, 'copper1'); K.put(cv, end & K.ell(H, W, 3.7, 17.9, 1.1, 2.3), 'copper0')
    # spout: short, rooted low on the right, turning up, a dark mouth
    sm, sv, su = _tube(H, W, (47, 29), (57.5, 15.5), 3.6, 1.9)
    K.snap(cv, sm, sv, clay[:4], [0.3, 0.52, 0.78])
    K.put(cv, sm & (su < -0.5) & (sv > 0.55), 'copper3')
    mouth = K.ell(H, W, 57.6, 15.2, 2.0, 1.2)
    K.put(cv, mouth, 'copper3'); K.put(cv, mouth & K.ell(H, W, 57.8, 15.4, 1.2, 0.7), 'copper0')
    # body: a squat sphere, flattened where the lid sits, a tucked foot
    cy_, rx_, ry_ = 27.6, 20.6, 13.6
    top, bot = 15, 40
    hws = []
    for y in range(top, bot + 1):
        d = (y + 0.5 - cy_) / ry_
        hw_ = rx_ * math.sqrt(max(0.0, 1 - d * d))
        if y > bot - 2:
            hw_ = min(hw_, 13.0 - (y - bot + 2) * 0.6)                          # the foot
        hws.append(max(hw_, 11.8 if y < cy_ else 0))
    bm, bv, bu = K.turned(H, W, cx, top, hws)
    K.snap(cv, bm, bv, clay, [0.24, 0.42, 0.64, 0.9])
    # burnished sheen: a soft lit band, and a crisp highlight on the shoulder
    for (x, y) in ((19, 19), (20, 19), (21, 18), (22, 18), (18, 20), (17, 22), (16, 24)):
        if bm[y, x]:
            cv.px(x, y, 'copper4')
    # carved line round the shoulder: a groove bowing down with the form, lit lip under it
    groove = K.bow_line(H, W, cx, 17.6, 19.0, 3.0, -0.97, 0.75) & bm
    K.shift(cv, groove, -1)
    K.shift(cv, K.sh(groove, 0, 1) & bm & ~groove & (bu < 0.2), 1)
    # foot ring shadow and a dark base line
    K.shift(cv, bm & (yy > bot - 2.5) & (bu > -0.7), -1)
    # tea stain run down from the spout's root
    for (x, y) in ((46, 30), (46, 31), (47, 32), (47, 33), (47, 34)):
        if bm[y, x]:
            cv.px(x, y, 'copper0' if y > 31 else 'copper1')
    # lid seat: a dark gap ring; the lid a shallow dome sitting in it
    seat = K.ell(H, W, cx, 15.6, 12.2, 3.4)
    K.put(cv, seat, 'copper0')
    lid = K.ell(H, W, cx, 15.0, 11.0, 3.0) | (K.ell(H, W, cx, 14.2, 8.4, 3.6) & (yy < 14.5))
    lv = 0.62 - (xx + 0.5 - cx) / 20 + 0.18 * (yy < 13) - 0.2 * (yy > 15.5)
    K.snap(cv, lid, lv, ['copper1', 'copper2', 'copper3', 'copper4'], [0.3, 0.56, 0.86])
    K.put(cv, lid & ~K.sh(lid, 0, -1) & (xx > cx - 5), 'copper1')                 # the lid's front edge in shade
    # chip out of the lid's edge: pale clay showing
    cv.px(39, 16, 'copper3'); cv.px(40, 16, 'copper3'); cv.px(39, 17, 'copper2'); cv.px(41, 16, 'copper0')
    # knob, and the steam hole
    km = K.ell(H, W, cx - 0.3, 9.4, 3.0, 2.6)
    kv = K.dome(H, W, km, R=2.5)
    K.snap(cv, km, kv, clay[1:], [0.4, 0.65, 0.95])
    K.put(cv, K.ell(H, W, cx - 0.3, 11.6, 1.8, 0.8) & ~km, 'copper1')              # the knob's neck
    cv.px(int(cx + 5), 13, 'copper0')
    # a cord tied from the knob to the handle so the lid can't fall
    cord = K.stroke(H, W, [(cx - 2.5, 10.5), (24, 12.0), (17, 16.0), (12, 20.0)], 1)
    K.put(cv, cord & ~km, 'red2')
    K.put(cv, cord & ~km & (xx > 22), 'red3')
    cv.px(int(cx - 3), 10, 'red4'); cv.px(int(cx - 4), 11, 'red1')
    return K.outline(cv, 2, 1)


@remake('kyusu_teapot', 'contact', 'Tokoname red-clay kyusu: squat burnished belly with a carved line, short spout, '
        'side handle, a chipped lid tied to the handle with a cord')
def kyusu():
    return kyusu_art()


# ---------------------------------------------------------------- natsume
LACQ = ['ink', 'ink1', 'stone0', 'stone1', 'stone2', 'cloud1']


def natsume_art():
    """Black lacquer tea caddy: rounded shoulders, a lid seam, a deep glossy shine
    that bends at the seam, gold maki-e pine, and the black worn through to the red
    undercoat on the edges hands have held for years."""
    W, H = 30, 28
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    cx, top, bot = 15.0, 5.0, 25.5
    hws = []
    for y in range(int(top), int(bot) + 1):
        t = (y + 0.5 - top) / (bot - top)
        edge = min(1.0, t / 0.2, (1 - t) / 0.14)
        hws.append(12.8 * (0.8 + 0.2 * math.sin(math.pi * (0.1 + 0.85 * t))) * (0.45 + 0.55 * math.sqrt(max(0.0, edge))))
    m, v, u = K.turned(H, W, cx, int(top), hws, refl=0.18)
    K.snap(cv, m, v, LACQ, [0.3, 0.5, 0.75, 1.0, 1.3])
    # the lid top seen from above: a dark disc with a lit far edge
    lt = K.ell(H, W, cx, top + 1.8, 9.6, 2.3)
    K.put(cv, lt, 'ink1'); K.put(cv, lt & (xx + 0.5 < cx + 1), 'stone0')
    K.put(cv, lt & ~K.sh(lt, 0, 1) & (xx + 0.5 < cx + 5), 'stone2')             # the far edge of the lid top
    K.put(cv, lt & ~K.sh(lt, 0, 1) & (xx + 0.5 < cx - 2) & (xx + 0.5 > cx - 7), 'cloud1')
    seam = 12
    K.put(cv, m & (yy == seam), 'ink')
    K.put(cv, m & (yy == seam + 1) & (u < 0.55), 'stone0')
    K.put(cv, m & (yy == seam - 1) & (u < 0.3), 'stone1')
    # the shine: a long window reflection, stepping where the lid meets the body
    for y in range(int(top) + 2, int(bot) - 2):
        if y in (seam, seam + 1):
            continue
        x = 8 if y < seam else 7
        cv.px(x, y, 'cloud2' if (y < seam - 1 or y in (seam + 3, seam + 4, seam + 5)) else 'stone3')
        if y < seam - 1 or seam + 2 < y < seam + 7:
            cv.px(x + 1, y, 'stone2')
    cv.px(21, 17, 'stone2'); cv.px(21, 18, 'stone2')                             # a second soft reflection
    # worn through to the red undercoat on the rounded edges
    for (x, y, c) in ((5, 7, 'red1'), (4, 8, 'red2'), (4, 9, 'red1'), (3, 14, 'red1'), (4, 13, 'red0'),
                      (11, 25, 'red0'), (12, 25, 'red1'), (13, 25, 'red0')):
        if m[y, x] or lt[y, x]:
            cv.px(x, y, c)
    # gold maki-e: a pine bough sweeping across the seam, needle fans, and a blossom
    bough = [(11, 15), (12, 14), (13, 14), (14, 13), (15, 12), (16, 12), (17, 11), (18, 11), (19, 10)]
    for (x, y) in bough:
        if y != seam:
            cv.px(x, y, 'gold1')
    for (fx, fy) in ((14, 12), (19, 9), (12, 16), (17, 15)):
        for (dx, dy) in ((-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-1, 0), (1, 0)):
            x, y = fx + dx, fy + dy
            if m[y, x] and y != seam:
                cv.px(x, y, 'gold3' if dy < 0 else 'gold2')
        if m[fy - 2, fx]:
            cv.px(fx, fy - 2, 'gold4')
    for (x, y, c) in ((21, 19, 'gold3'), (22, 18, 'gold3'), (23, 19, 'gold3'), (22, 20, 'gold2'), (22, 19, 'red3')):
        cv.px(x, y, c)
    # the gold is rubbed thin where thumbs go
    for (x, y) in ((18, 11), (15, 12)):
        cv.px(x, y, 'gold0')
    return K.outline(cv, 2, 1)


@remake('natsume_caddy', 'contact', 'Black lacquer natsume tea caddy with gold maki-e pine; the black is worn through '
        'to the red undercoat on its edges')
def natsume():
    return natsume_art()


# ---------------------------------------------------------------- chasen
def chasen_art():
    """Bamboo whisk: the handle with its node and a cut top, the thread binding at
    the waist, a bulb of fine tines bowing out and curling back in at the tips
    (each tine lit on one side), the inner bundle between them, two tines sprung."""
    W, H = 22, 36
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    cx = 11.0
    bam = ['wood3', 'paper1', 'paper2', 'paper3', 'paper4']
    # handle: a bamboo cylinder
    hm, hv, hu = K.turned(H, W, cx, 2, [3.3] * 11)
    K.snap(cv, hm, hv, bam, [0.3, 0.5, 0.72, 0.95])
    top = K.ell(H, W, cx, 2.4, 3.3, 1.2)
    K.put(cv, top, 'paper3'); K.put(cv, K.ell(H, W, cx + 0.3, 2.5, 1.6, 0.6), 'wood3')
    for x in range(int(cx - 3), int(cx + 4)):                                    # the node: a ridge
        cv.px(x, 6, 'paper4' if x < cx else 'paper2')
        cv.px(x, 7, 'paper1' if x < cx + 1 else 'wood3')
    cv.px(int(cx - 2), 9, 'paper4'); cv.px(int(cx - 2), 10, 'paper4')
    # binding thread: two dark turns
    for y in (12, 13):
        for x in range(int(cx - 4), int(cx + 4)):
            cv.px(x, y, 'ink' if (x + y) % 3 else 'wood1')
    cv.px(int(cx - 3), 12, 'wood2')
    # bulb of tines
    b0, b1 = 14, 32
    hwf = lambda t: 2.8 + 6.6 * math.sin(math.pi * min(1.0, t * 0.9 + 0.05)) ** 0.75
    n = 7
    inner = np.zeros((H, W), bool)
    for y in range(b0, b1 + 1):
        t = (y - b0) / (b1 - b0)
        hw = hwf(t)
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw))):
            uu = (x + 0.5 - cx) / hw
            if abs(uu) > 1:
                continue
            k = (uu + 1) / 2 * (2 * n)                 # tine coordinate
            on = (k % 2) < 1.1
            lit = uu < -0.25
            if abs(uu) < 0.45 and 0.12 < t < 0.85:     # the inner bundle seen between the tines
                c = 'wood3' if not on else ('paper2' if uu < 0 else 'paper1')
                inner[y, x] = True
            elif on:
                c = 'paper4' if lit else ('paper3' if uu < 0.35 else 'paper2')
            else:
                c = 'paper2' if lit else ('paper1' if uu < 0.5 else 'wood3')
            cv.px(x, y, c)
    # the tips curl inwards: a scalloped hem, each curl lit on top
    for k in range(-4, 5):
        x = int(round(cx - 0.5 + k * 1.75))
        cv.px(x, b1 + 1, 'paper3' if k < 1 else 'paper2')
        cv.px(x + (1 if k < 0 else -1), b1 + 2, 'paper1' if k < 1 else 'wood3')
    # two sprung tines
    cv.px(int(cx + 8), 23, 'paper2'); cv.px(int(cx + 9), 24, 'paper2'); cv.px(int(cx + 9), 25, 'paper1')
    cv.px(int(cx - 9), 27, 'paper4'); cv.px(int(cx - 10), 28, 'paper3')
    # a stain of matcha in the tines
    for (x, y) in ((13, 28), (14, 29), (12, 30), (15, 27)):
        cv.px(x, y, 'leaf2' if (x + y) % 2 else 'leaf1')
    return K.outline(cv, 2, 1)


@remake('chasen_whisk', 'contact', 'Bamboo matcha whisk: node on the handle, thread binding, a bulb of fine tines curled '
        'in at the tips, two sprung and the tips green with matcha')
def chasen():
    return chasen_art()


# ---------------------------------------------------------------- chashaku
def chashaku_art():
    """Bamboo tea scoop lying on the counter: a slender bowed strip with a lit top,
    a shaded side and the darker skin, the node as a raised ring, a split along the
    grain, and the bent scoop tip still dusted with matcha."""
    W, H = 42, 11
    cv = Canvas(W, H)
    L = 33
    yof = lambda x: 6 - 1.5 * math.sin(math.pi * (x - 1) / (L - 1))
    for x in range(1, L + 1):
        t = (x - 1) / (L - 1)
        y = int(round(yof(x)))
        cv.px(x, y, 'paper4' if t > 0.06 else 'paper3')
        cv.px(x, y + 1, 'paper2' if t > 0.06 else 'paper1')
        cv.px(x, y + 2, 'wood3' if t > 0.5 else 'paper1')                    # the skin side shows past the node
    for x in range(22, 30):                                                   # a split along the grain
        cv.px(x, int(round(yof(x))) + 1, 'paper1')
    # node: a raised ring, lit on its left, a dark line where it rises
    nx = 18
    ny = int(round(yof(nx)))
    cv.px(nx, ny - 1, 'paper4'); cv.px(nx + 1, ny - 1, 'paper3')
    cv.px(nx - 1, ny, 'wood3'); cv.px(nx - 1, ny + 1, 'wood3'); cv.px(nx - 1, ny + 2, 'wood2')
    cv.px(nx, ny, 'white'); cv.px(nx, ny + 1, 'paper3'); cv.px(nx, ny + 2, 'paper1')
    cv.px(nx + 1, ny, 'paper3'); cv.px(nx + 1, ny + 1, 'paper2'); cv.px(nx + 1, ny + 2, 'wood3')
    # the scoop tip, bent up, a little hollow with matcha dust in it
    for k, (dx, dy) in enumerate(((0, 0), (1, 0), (2, -1), (3, -1), (4, -2), (5, -3), (6, -3))):
        x, y = L + 1 + dx, int(round(yof(L))) + dy
        cv.px(x, y, 'paper4' if k > 1 else 'paper3')
        cv.px(x, y + 1, 'paper2' if k < 5 else 'paper1')
        cv.px(x, y + 2, 'wood3' if k < 4 else 'wood2')
    ty = int(round(yof(L)))
    cv.px(L + 3, ty, 'leaf4'); cv.px(L + 4, ty - 1, 'leaf3'); cv.px(L + 3, ty + 1, 'leaf2'); cv.px(L + 5, ty - 1, 'leaf4')
    cv.px(L + 7, ty - 3, 'white')
    cv.px(1, 6, 'paper1'); cv.px(1, 7, 'wood3')                               # the cut end of the handle
    return K.outline(cv, 2, 1)


@remake('chashaku_scoop', 'contact', 'Bamboo tea scoop with its node, darker skin and bent tip dusted with matcha')
def chashaku():
    return chashaku_art()


# ---------------------------------------------------------------- tea runner
def runner_art():
    """Indigo cotton tea mat lying flat on the counter: hemmed edges with running
    stitch, sashiko seigaiha waves in pale thread, a worn pale patch where the cups
    go, a darned repair, a tea ring, two soft wrinkles, and fringed ends splaying
    out onto the wood."""
    W, H = 198, 21
    cv = Canvas(W, H)
    h = 16
    y0 = 2
    x_l, x_r = 6, W - 7
    yy, xx = K.grid(H, W)
    inset = lambda y: (h - 1 - (y - y0)) * 0.3                # the far edge recedes
    body = np.zeros((H, W), bool)
    for y in range(y0, y0 + h):
        a = inset(y)
        body[y, int(round(x_l + a)):int(round(x_r - a)) + 1] = True
    K.put(cv, body, 'indigo2')
    # sashiko seigaiha: rows of overlapping wave arcs in pale thread, each with an inner arc
    arc = [(0, 2), (1, 1), (2, 0), (3, 0), (4, 0), (5, 1), (6, 2)]
    inner_arc = [(2, 2), (3, 1), (4, 2)]
    for r_, y in enumerate(range(y0 + 3, y0 + h - 4, 3)):
        a = inset(y)
        off = 0 if r_ % 2 == 0 else 4
        for x in range(int(x_l + a) + off - 8, int(x_r - a), 8):
            for (dx, dy) in arc:
                if body[y + dy, x + dx] and y + dy < y0 + h - 3:
                    cv.px(x + dx, y + dy, 'indigo3')
            for (dx, dy) in inner_arc:
                if body[y + dy, x + dx] and y + dy < y0 + h - 3:
                    cv.px(x + dx, y + dy, 'indigo1')
    # hems: folded edges with running stitch
    for y in (y0, y0 + 1, y0 + h - 2, y0 + h - 1):
        K.put(cv, body & (yy == y), 'indigo1' if y in (y0, y0 + h - 1) else 'indigo2')
    for x in range(W):
        if body[y0 + 1, x] and x % 4 < 2:
            cv.px(x, y0 + 1, 'indigo3')
        if body[y0 + h - 2, x] and (x + 1) % 4 < 2:
            cv.px(x, y0 + h - 2, 'cloud0')
    K.put(cv, body & (yy == y0 + h - 1), 'indigo0')                                # the front edge's thickness
    K.put(cv, body & (yy == y0), 'indigo3')                                        # far edge catches the light
    # the cloth is worn pale where the cups stand and slide
    worn = body & K.ell(H, W, 120, y0 + 8, 26, 5) & (yy > y0 + 1) & (yy < y0 + h - 2)
    K.shift(cv, worn & K.ell(H, W, 120, y0 + 8, 18, 3.6), 1, only=('indigo',))
    # a tea ring left by a wet cup
    ring = K.ell(H, W, 58, y0 + 8, 5.5, 2.8) & ~K.ell(H, W, 58, y0 + 8, 4.4, 1.9)
    K.put(cv, ring & body & (xx < 61), 'indigo1')
    # a darned repair: a patch of mismatched cloth sewn on with big stitches
    for y in range(y0 + 5, y0 + 10):
        for x in range(151, 159):
            if body[y, x]:
                cv.px(x, y, 'indigo1')
    for x in range(151, 159):
        cv.px(x, y0 + 5, 'indigo2')
    for k, (x, y) in enumerate(((150, y0 + 6), (150, y0 + 8), (159, y0 + 6), (159, y0 + 8), (153, y0 + 4), (156, y0 + 4),
                                (153, y0 + 10), (156, y0 + 10))):
        cv.px(x, y, 'cloud1')
    cv.px(154, y0 + 7, 'indigo0'); cv.px(155, y0 + 7, 'indigo0')
    # two soft wrinkles: a lit crest and a shadow trough across the cloth
    for (wx, wl) in ((32, 16), (176, 12)):
        for k in range(wl):
            y = y0 + 3 + k * (h - 6) // wl
            x = wx + int(round(k * 0.45))
            if body[y, x]:
                cv.px(x, y, 'indigo3'); cv.px(x + 1, y, 'indigo1')
    # fringe at both ends: a knotted band, then loose threads splaying out onto the counter
    for side in (-1, 1):
        for k, y in enumerate(range(y0 + 1, y0 + h)):
            a = inset(y)
            xe = int(round(x_l + a)) if side < 0 else int(round(x_r - a))
            cv.px(xe, y, 'indigo0' if k % 3 == 1 else 'indigo1')                 # the knotted edge
            if k % 2 == 0:
                ln = 4 + (k * 5) % 3
                for j in range(1, ln):
                    x = xe + side * j
                    yo = y + (1 if j > ln - 2 and k % 4 == 0 else 0)
                    if 0 < x < W - 1 and 0 < yo < H - 1:
                        cv.px(x, yo, 'indigo3' if j < ln - 1 else 'indigo2')
    return K.outline(cv, 2, 1)


@remake('tea_runner', 'none', 'Indigo cotton tea mat: sashiko seigaiha waves, hemmed edges, a worn pale patch, a '
        'darned repair, a tea ring and fringed ends')
def tea_runner():
    return runner_art()


# ---------------------------------------------------------------- yunomi tray
def tray_art():
    """Negoro-style lacquer tray: red over black, the red worn through to the black
    on the rim and the corners, the glossy top mirroring the four cups that stand on
    it, gold dots at the corners, a contact shadow under each cup."""
    W, H = 114, 40
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    back, front, bot = 23, 31, 37
    top = np.zeros((H, W), bool)
    for y in range(back, front + 1):
        a = (front - y) * 0.35
        top[y, int(round(2 + a)):int(round(W - 2 - a))] = True
    face = (yy > front) & (yy <= bot) & (xx >= 2) & (xx < W - 2)
    K.put(cv, top, 'red2')
    K.put(cv, top & (yy > back + 2) & (xx < 60), 'red3')                            # the sheen nearer the light
    # raised rim round the top: a lit inner lip at the back, a lit edge at the front
    rimb = top & (yy <= back + 1)
    K.put(cv, rimb, 'red3'); K.put(cv, top & (yy == back), 'red4')
    K.put(cv, top & (yy == back + 2), 'red1')                                      # inside the back rim, in shade
    side_l = top & (xx < 2 + (front - yy) * 0.35 + 2)
    side_r = top & (xx > W - 4 - (front - yy) * 0.35)
    K.put(cv, side_l, 'red4'); K.put(cv, side_r, 'red1')
    K.put(cv, top & (yy == front), 'red4')
    # the front face: lit top edge, darker below, black at the bottom edge
    K.put(cv, face, 'red2')
    K.put(cv, face & (yy == front + 1), 'red3')
    K.put(cv, face & (yy >= bot - 1), 'red1')
    K.put(cv, face & (yy == bot), 'red0')
    K.put(cv, face & (xx > W - 6), 'red1')
    K.put(cv, face & (xx < 4), 'red3')
    # worn through to the black: the corners and along the front edge where hands lift it
    for (x0, x1, y) in ((3, 9, front + 1), (24, 30, front + 1), (W - 10, W - 5, front + 1), (52, 55, back), (3, 6, back + 4)):
        for x in range(x0, x1):
            if top[y, x] or face[y, x]:
                cv.px(x, y, 'ink1' if (x - x0) % 4 else 'red0')
    for (x, y) in ((2, front + 2), (2, front + 3), (3, front + 2), (W - 3, front + 2), (W - 3, front + 3), (W - 3, bot - 1)):
        cv.px(x, y, 'ink1')
    # gold dots on the front corners
    for x in (6, W - 8):
        cv.px(x, front + 3, 'gold3'); cv.px(x + 1, front + 3, 'gold2'); cv.px(x, front + 4, 'gold1')
    # the cups, each mirrored darkly in the lacquer under it and with its own contact shadow
    for i, t in enumerate(('matcha', 'hojicha', 'sencha', 'water')):
        cup = yunomi_art(t, i)
        x0 = 5 + i * 26
        sh_m = K.ell(H, W, x0 + 12.5, 30.0, 11.0, 2.0) & top
        K.shift(cv, sh_m, -1, only=('red',))
        refl = cup.a[::-1][:6, :, 3] > 0
        rm = np.zeros((H, W), bool)
        rm[31 - 0:31 + 0 + 1, :] = False
        ys, xs_ = np.nonzero(refl)
        for y_, x_ in zip(ys, xs_):
            Y, X = 31 + y_, x0 + x_
            if 0 <= Y < H and 0 <= X < W and top[Y, X] and y_ < 2:
                cv.px(X, Y, 'red1')
        cv.blit(cup, x0, 0)
    return K.outline(cv, 2, 1)


@remake('yunomi_tray', 'contact', 'Negoro lacquer tray (red over black, worn through on the edges) with four ribbed '
        'yunomi: matcha, hojicha, sencha, water')
def tray():
    return tray_art()


# ---------------------------------------------------------------- incense burner
F8 = 8


def incense_art(f):
    """Bronze koro on three legs: a lit lip with an engraved band, green patina in
    the hollows, grey ash in the bowl, a stick with a glowing tip, and a ribbon of
    smoke that rises, curls and thins into wisps (loops over 8 frames)."""
    W, H = 36, 60
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    bronze = ['gold0', 'gold1', 'gold2', 'gold3', 'gold4']
    cx = 18.0
    # two back legs, then the round body, then the front leg over it
    for (lx, c, c2) in ((8, 'gold1', 'gold2'), (27, 'gold0', 'gold1')):
        for y in range(50, 57):
            cv.px(lx, y, c2 if lx < 20 else c); cv.px(lx + 1, y, c)
        cv.px(lx - 1 if lx < 20 else lx + 2, 56, c)
    cy_, rx_, ry_ = 46.6, 14.8, 8.2
    hws = []
    for y in range(41, 56):
        d = (y + 0.5 - cy_) / ry_
        hws.append(max(11.6 if y < cy_ else 0, rx_ * math.sqrt(max(0.0, 1 - d * d))))
    m, v, u = K.turned(H, W, cx, 41, hws)
    K.snap(cv, m, v, bronze, [0.28, 0.5, 0.76, 1.05])
    # engraved band round the shoulder: a dark line with a lit line under it
    band = K.bow_line(H, W, cx, 13.8, 44.2, 2.8, -0.94, 0.9) & m
    K.shift(cv, band, -1)
    K.shift(cv, K.sh(band, 0, 1) & m & ~band & (u < 0.3), 1)
    # a soft highlight on the shoulder
    for (x, y) in ((9, 46), (10, 45), (11, 45), (8, 47)):
        if m[y, x]:
            cv.px(x, y, 'gold4')
    # patina: teal-green collecting under the band and low on the bowl
    for (x, y, c) in ((12, 48, 'teal1'), (13, 48, 'teal2'), (13, 49, 'teal1'), (14, 49, 'teal0'),
                      (24, 48, 'teal0'), (25, 48, 'teal1'), (25, 49, 'teal0'), (19, 53, 'teal0'), (20, 53, 'teal0')):
        if m[y, x]:
            cv.px(x, y, c)
    # front leg: a short curled foot
    for y in range(53, 58):
        cv.px(18, y, 'gold2' if y < 56 else 'gold1'); cv.px(19, y, 'gold1')
    cv.px(17, 57, 'gold2'); cv.px(20, 57, 'gold0'); cv.px(18, 53, 'gold3')
    # lip and ash
    lip = K.ell(H, W, cx, 42.5, 14.8, 3.4)
    K.put(cv, lip, 'gold2')
    K.put(cv, lip & (xx > cx + 7), 'gold1')
    K.put(cv, lip & (xx < cx - 2) & (yy > 42), 'gold3')
    K.put(cv, lip & (xx < cx - 6) & (xx > cx - 11) & (yy > 43), 'gold4')
    ash = K.ell(H, W, cx + 0.3, 42.6, 12.6, 2.4)
    K.put(cv, ash, 'stone2')
    K.put(cv, ash & (yy < 42), 'stone1')
    K.put(cv, ash & K.ell(H, W, cx + 3, 43.0, 5.0, 1.2), 'stone3')
    cv.px(13, 43, 'stone4'); cv.px(22, 42, 'stone3')
    # the stick, a glowing tip with a fleck of ash
    for y in range(26, 42):
        cv.px(18, y, 'red2' if y > 27 else 'red1')
        cv.px(19, y, 'red1')
    glow = (f % 4) in (1, 2)
    cv.px(18, 25, 'fire5' if glow else 'fire4'); cv.px(19, 25, 'fire3')
    cv.px(18, 24, 'stone3'); cv.px(19, 24, 'stone2')
    # smoke: a thin thread rising from the tip, swaying wider as it climbs, then
    # spreading into a soft ribbon that breaks and drifts (loops over 8 frames)
    ph = 2 * math.pi * f / F8
    for j in range(23):
        y = 23 - j
        amp = 0.3 + j * 0.17
        x = 18.5 + math.sin(j * 0.45 - ph) * amp + j * 0.06
        if ((j * 2 + f * 3) % 14) in (12, 13) and j > 7:
            continue                                            # a break drifting up the ribbon
        xi = int(math.floor(x))
        if j < 11:
            cv.px(xi, y, 'cloud2' if j < 6 else 'cloud1')
        else:
            side = 1 if math.cos(j * 0.45 - ph) > 0 else -1
            cv.px(xi, y, 'cloud1')
            if j > 14:
                cv.px(xi + side, y, 'cloud0')
    return K.outline(cv, 2, 1)


@remake('incense_burner', 'contact', 'Bronze incense burner on three legs, green patina, ash in the bowl, a glowing stick '
        'and smoke curling up (8 frames)')
def incense():
    return [incense_art(f) for f in range(F8)]


# ---------------------------------------------------------------- candle
def candle_art(f):
    """A melted candle stub in a little brass dish: wax runs down the side and pools
    in the dish, the top is a soft crater lit warm by the flame, the flame has a
    blue root, a bright core and a flickering tip (8 frames)."""
    W, H = 20, 44
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    wax = ['paper1', 'paper2', 'paper3', 'paper4', 'white']
    cx = 10.0
    # dish: a shallow brass saucer with a lit rim
    dm, dv, du = K.vessel(H, W, cx, 38.6, 40.6, lambda t: 8.4 - 1.2 * t, 2.0)
    K.snap(cv, dm, dv, ['gold0', 'gold1', 'gold2', 'gold3'], [0.3, 0.55, 0.85])
    rim = K.ell(H, W, cx, 38.6, 8.4, 2.0)
    K.put(cv, rim, 'gold2'); K.put(cv, rim & (xx < cx - 2), 'gold3')
    K.put(cv, K.ell(H, W, cx + 0.2, 38.8, 7.0, 1.3), 'gold1')
    # wax pooled in the dish
    pool = K.ell(H, W, cx + 1.2, 38.6, 5.8, 1.2)
    K.put(cv, pool, 'paper3'); K.put(cv, pool & (xx > cx + 3), 'paper2')
    # the stub
    m, v, u = K.vessel(H, W, cx, 21.0, 37.6, lambda t: 4.8 + 0.3 * t, 1.4)
    K.snap(cv, m, v, wax, [0.3, 0.52, 0.78, 1.25])
    # the warm light of the flame on the top of the wax
    top = K.ell(H, W, cx, 21.0, 4.8, 1.4)
    K.put(cv, top, 'paper4')
    K.put(cv, K.ell(H, W, cx + 0.4, 21.3, 3.2, 0.8), 'gold4' if f % 3 else 'paper4')
    # runs of wax down the side, each a lit bead with a shadow side
    for (x, y0, ln) in ((5, 21, 7), (14, 22, 4), (8, 22, 3), (12, 23, 9)):
        for y in range(y0, y0 + ln):
            cv.px(x, y, 'paper4' if x < cx else 'paper3')
            if x + 1 < W and m[y, x + 1]:
                cv.px(x + 1, y, 'paper2' if x < cx else 'paper1')
        cv.px(x, y0 + ln, 'paper3' if x < cx else 'paper2')
    cv.px(4, 26, 'paper3'); cv.px(4, 27, 'paper4'); cv.px(4, 28, 'paper3')      # a drip standing proud
    # wick
    cv.px(int(cx), 19, 'ink'); cv.px(int(cx), 20, 'wood1')
    # flame: height and lean flicker; blue root, white-gold core, orange edge, red tip
    hgt = [10, 11, 10, 9, 10, 12, 11, 9][f]
    lean = [0, 0.5, 1, 0.5, 0, -0.5, -0.5, 0][f]
    for k in range(hgt):
        t = k / (hgt - 1)
        y = 18 - k
        x = cx + lean * t * t * 1.6
        hw = 2.2 * math.sin(math.pi * min(1, 0.25 + t * 0.9)) ** 0.8 * (1 - t * 0.55)
        for xi in range(int(math.floor(x - hw)), int(math.ceil(x + hw)) + 1):
            d = abs(xi + 0.5 - x) / max(0.6, hw)
            if d > 1.05:
                continue
            if t < 0.12:
                c = 'sky2' if d > 0.7 else 'fire3'
            elif d < 0.45 and t < 0.6:
                c = 'white' if t < 0.4 else 'fire5'
            elif d < 0.8 and t < 0.85:
                c = 'fire4'
            else:
                c = 'fire3' if t < 0.85 else 'fire2'
            cv.px(xi, y, c)
    return K.outline(cv, 2, 1)


@remake('candle', 'contact', 'Melted candle stub in a brass dish: wax runs, a lit crater, a flickering flame (8 frames)')
def candle():
    return [candle_art(f) for f in range(F8)]


# ---------------------------------------------------------------- journal
def journal_closed_art():
    """The keeper's journal, shut: a red cloth cover worn pale at the corners and
    along the spine, a gold label, a green ribbon hanging out, the page block
    showing at the front, its edges thumbed dark."""
    W, H = 42, 15
    cv = Canvas(W, H)
    # page block (front edge), under the cover
    for y in range(9, 13):
        for x in range(3, 39):
            cv.px(x, y, 'paper3' if (y + x // 7) % 3 else 'paper2')
    for x in range(3, 39):
        cv.px(x, 12, 'paper1')
        if x % 9 in (2, 3):
            cv.px(x, 10, 'paper1')                                    # thumbed, grubby pages
    # cover: top board seen from above, a thick front edge
    for y in range(1, 9):
        for x in range(1, 41):
            cv.px(x, y, 'red2')
    for x in range(1, 41):
        cv.px(x, 1, 'red4'); cv.px(x, 8, 'red1'); cv.px(x, 9, 'red0' if x > 3 else 'red1')
    for x in range(2, 40):
        cv.px(x, 2, 'red3')
    # spine at the left, rounded, cloth worn through to the board
    for y in range(1, 10):
        cv.px(1, y, 'red1'); cv.px(2, y, 'red3'); cv.px(3, y, 'red2'); cv.px(4, y, 'red1')
    for (x, y) in ((2, 3), (2, 4), (3, 6), (2, 7)):
        cv.px(x, y, 'paper1')
    # worn corners: cloth rubbed off, the grey board beneath
    for (x, y, c) in ((40, 1, 'paper1'), (39, 1, 'paper2'), (40, 2, 'paper0'), (40, 8, 'paper0'), (39, 8, 'paper1'),
                      (40, 7, 'paper1')):
        cv.px(x, y, c)
    # gold label with a rune, the gilt flaking
    for y in range(3, 7):
        for x in range(17, 30):
            cv.px(x, y, 'gold2')
    for x in range(17, 30):
        cv.px(x, 3, 'gold3'); cv.px(x, 6, 'gold1')
    for (x, y) in ((19, 4), (20, 5), (22, 4), (23, 4), (23, 5), (25, 5), (26, 4), (27, 5)):
        cv.px(x, y, 'gold0')
    cv.px(28, 4, 'red2'); cv.px(29, 5, 'red2')                       # flaked gilt
    # ribbon bookmark hanging out at the front
    for y in range(8, 14):
        cv.px(32, y, 'jade3' if y < 11 else 'jade2'); cv.px(33, y, 'jade2' if y < 11 else 'jade1')
    cv.px(32, 13, 'jade1'); cv.px(34, 13, 'jade1')
    return K.outline(cv, 2, 1)


def journal_open_art():
    """The journal lying open: two pages bowing up from the stitched gutter, lines of
    rune handwriting in brown ink with a correction, a pressed ginkgo leaf, a tea ring,
    the page block thickness at each side and the red cover under it."""
    rng = random.Random(3400)
    W, H = 68, 24
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    g = 34                                                   # the gutter
    # cover under the pages
    cov = K.poly(H, W, [(1, 21), (4, 4), (g, 6), (W - 4, 4), (W - 1, 21), (g, 22.5)])
    K.put(cv, cov, 'red1')
    K.put(cv, cov & (yy > 20), 'red0')
    # page blocks: each page bows up from the gutter, then drops at the outer edge
    lp = K.poly(H, W, [(3, 20), (5.5, 4), (16, 3), (g - 1, 5.5), (g - 1, 21), (16, 19.5)])
    rp = K.poly(H, W, [(g + 1, 21), (g + 1, 5.5), (W - 16, 3), (W - 6.5, 4), (W - 4, 20), (W - 16, 19.5)])
    K.put(cv, lp, 'paper4'); K.put(cv, rp, 'paper3')
    K.put(cv, lp & (xx > g - 6), 'paper3'); K.put(cv, rp & (xx < g + 5), 'paper2')    # curving down into the gutter
    K.put(cv, rp & (xx > W - 10), 'paper2')
    # stacked page edges at both outer sides and along the bottom
    for y in range(4, 21):
        cv.px(int(3 + (20 - y) * 0.15), y, 'paper2'); cv.px(int(W - 4 - (20 - y) * 0.15), y, 'paper1')
    K.put(cv, (lp | rp) & ~K.sh(lp | rp, 0, -1), 'paper1')
    # the gutter: a shadow and the stitching
    for y in range(5, 22):
        cv.px(g, y, 'paper0'); cv.px(g - 1, y, 'paper2')
        if y % 3 == 0:
            cv.px(g, y, 'wood2')
    # handwriting: small brown script, a struck-out word, a heading on the right page
    for k, y in enumerate(range(7, 20, 3)):
        w_ = 22 if k < 4 else 12
        K.scrawl(cv, 7 + (k % 2), y, w_ - (k % 3), 'wood1', rng, light='wood3')
    for x in range(14, 21):
        cv.px(x, 12, 'red1')                                 # a word struck out in red
    for k, y in enumerate(range(7, 12, 3)):
        K.scrawl(cv, g + 4, y, 22 - k * 6, 'wood1', rng, light='wood3')
    # pressed ginkgo leaf on the right page
    leaf = K.blob(H, W, [(46, 18), (49, 13), (53, 12), (57, 13), (58, 16), (54, 17)])
    K.put(cv, leaf & rp, 'gold2')
    K.put(cv, leaf & rp & (xx < 52) & (yy < 16), 'gold3')
    cv.line(46, 19, 50, 16, 'gold1')
    for (x, y) in ((52, 13), (55, 14), (50, 15)):
        cv.px(x, y, 'gold1')
    # a tea ring on the left page
    ring = K.ell(H, W, 23, 16, 4.0, 2.2) & ~K.ell(H, W, 23, 16, 3.0, 1.4)
    K.put(cv, ring & lp & ((xx + yy) % 5 != 0), 'paper2')
    return K.outline(cv, 2, 1)


@remake('journal_closed', 'contact', "Keeper's journal (closed): red cloth cover worn at the corners, gilt label, ribbon "
        "bookmark - lives in the drawer")
def journal_closed():
    return journal_closed_art()


@remake('journal_open', 'contact', "Keeper's journal lying open: rune handwriting, a struck-out word, a tea ring and a "
        "pressed ginkgo leaf")
def journal_open():
    return journal_open_art()


# ---------------------------------------------------------------- drawer
def drawer_art():
    """The journal drawer pulled open: hinoki sides with dovetails, the dark inside
    with the journal, a folded paper, a coin and a stub of pencil, the front with its
    grain, a worn patch round the iron ring pull."""
    import woodgrain as WG
    W, H = 114, 46
    cv = Canvas(W, H)
    yy, xx = K.grid(H, W)
    # the open box seen from above: back edge, two sides, the dark inside
    box = (yy >= 1) & (yy < 13) & (xx >= 1) & (xx < W - 1)
    K.put(cv, box, 'hinoki1')
    inside = (yy >= 3) & (yy < 13) & (xx >= 4) & (xx < W - 4)
    K.put(cv, inside, 'wood0')
    K.put(cv, inside & (yy >= 9), 'wood1')                                          # the floor, nearer the light
    K.put(cv, (yy == 1) & box, 'hinoki3'); K.put(cv, (yy == 2) & box & (xx > 3) & (xx < W - 4), 'hinoki2')
    for x in (1, 2, 3):
        K.put(cv, box & (xx == x), 'hinoki3' if x == 2 else 'hinoki2')
    for x in (W - 4, W - 3, W - 2):
        K.put(cv, box & (xx == x), 'hinoki1' if x == W - 3 else 'hinoki0')
    for y in (4, 7, 10):                                                           # dovetails on the side
        cv.px(2, y, 'hinoki1'); cv.px(W - 3, y, 'hinoki0')
    # inside: the journal, a folded paper, a coin, a pencil stub
    j = journal_closed_art()
    cv.blit(j, 12, -1)
    for y in range(4, 8):
        for x in range(60, 74):
            cv.px(x, y, 'paper3' if y > 4 else 'paper4')
    for x in range(60, 74):
        cv.px(x, 8, 'paper1')
    cv.line(66, 4, 68, 8, 'paper2')
    K.put(cv, K.ell(H, W, 84, 7, 3.0, 1.8), 'gold2'); cv.px(83, 6, 'gold4'); cv.px(85, 8, 'gold1'); cv.px(84, 7, 'gold3')
    for x in range(92, 100):
        cv.px(x, 10, 'gold2' if x > 93 else 'wood2'); cv.px(x, 11, 'gold1' if x > 93 else 'wood1')
    cv.px(91, 10, 'ink'); cv.px(100, 10, 'paper3')
    # the front: a hinoki board with real grain, bevelled edges
    fy0, fy1 = 13, H - 2
    WG.board(cv, 1, fy0, W - 2, fy1 - fy0 + 1, 'hinoki', 2, 7.3, 'h', ring=3.0)
    K.put(cv, (yy == fy0) & (xx >= 1) & (xx < W - 1), 'hinoki4')
    K.put(cv, (yy == fy0 + 1) & (xx >= 2) & (xx < W - 2), 'hinoki3')
    K.put(cv, (xx == 1) & (yy >= fy0) & (yy <= fy1), 'hinoki3')
    K.put(cv, (xx == W - 2) & (yy >= fy0) & (yy <= fy1), 'hinoki0')
    K.put(cv, (yy == fy1) & (xx >= 1) & (xx < W - 1), 'hinoki0')
    K.put(cv, (yy == fy1 - 1) & (xx >= 2) & (xx < W - 2), 'hinoki1')
    # a worn, darkened patch round the pull, where fingers go
    pcx, pcy = W // 2, 13 + (H - 15) // 2 + 1
    worn = K.ell(H, W, pcx, pcy + 1, 7, 4)
    K.shift(cv, worn & (yy > fy0 + 1) & (yy < fy1 - 1), -1, only=('hinoki',))
    # iron ring pull on a plate
    plate = K.ell(H, W, pcx, pcy - 3, 2.6, 1.6)
    K.put(cv, plate, 'stone2'); cv.px(pcx - 1, pcy - 4, 'stone3')
    ring = K.ell(H, W, pcx, pcy + 1.2, 4.2, 3.6) & ~K.ell(H, W, pcx, pcy + 1.2, 3.0, 2.4)
    K.put(cv, ring, 'stone1')
    K.put(cv, ring & (xx < pcx) & (yy < pcy + 1), 'stone3')
    K.put(cv, ring & (yy > pcy + 2), 'stone0')
    K.put(cv, K.sh(ring, 1, 1) & ~ring & ~plate & (yy > fy0), 'hinoki0')          # its shadow on the board
    # chips on the front edge, a nail
    for (x, y, c) in ((20, fy0, 'hinoki2'), (21, fy0, 'hinoki2'), (88, fy0, 'hinoki1'), (89, fy0 + 1, 'hinoki2')):
        cv.px(x, y, c)
    cv.px(6, fy0 + 4, 'stone1'); cv.px(W - 7, fy0 + 4, 'stone1')
    return K.outline(cv, 2, 1)


@remake('drawer_open', 'none', 'Drawer pulled open with the journal inside (a folded note, a coin, a pencil stub) - '
        'swap in over the closed drawer')
def drawer_open():
    return drawer_art()
