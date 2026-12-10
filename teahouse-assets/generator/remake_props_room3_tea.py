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
    K.snap(cv, glazed, v, GLAZE_W, [0.24, 0.42, 0.6, 0.83, 1.3])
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
    # sashiko seigaiha: overlapping arcs in pale thread, stitched as short dashes
    cell = 12
    for y in range(y0 + 3, y0 + h - 3):
        for x in range(W):
            if not body[y, x]:
                continue
            a = inset(y)
            uu = x - (x_l + a)
            row = (y - y0 - 3) // 4
            ccx = (uu // cell) * cell + cell / 2 + (cell / 2 if row % 2 else 0)
            r = math.hypot((uu - ccx) * 0.85, ((y - y0 - 3) % 4 + 0.5) * 2.6)
            if abs(r - 5.2) < 0.5:
                cv.px(x, y, 'indigo3')
            elif abs(r - 2.8) < 0.42:
                cv.px(x, y, 'indigo1')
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
    # a darned repair: a patch of paler cloth with criss-cross stitches
    for y in range(y0 + 5, y0 + 10):
        for x in range(150, 160):
            if body[y, x]:
                cv.px(x, y, 'indigo3' if (x + y) % 2 else 'indigo2')
    for y in range(y0 + 5, y0 + 10):
        cv.px(150, y, 'indigo1'); cv.px(159, y, 'indigo1')
    for x in range(150, 160):
        cv.px(x, y0 + 4, 'indigo1'); cv.px(x, y0 + 10, 'indigo1')
    for k in range(4):
        cv.px(152 + k * 2, y0 + 6, 'cloud1'); cv.px(153 + k * 2, y0 + 8, 'cloud1')
    # two soft wrinkles: a lit crest and a shadow trough across the cloth
    for (wx, wl) in ((32, 16), (176, 12)):
        for k in range(wl):
            y = y0 + 3 + k * (h - 6) // wl
            x = wx + int(round(k * 0.45))
            if body[y, x]:
                cv.px(x, y, 'indigo3'); cv.px(x + 1, y, 'indigo1')
    # fringe at both ends: threads splaying out onto the counter, knotted in bunches
    for side in (-1, 1):
        for k, y in enumerate(range(y0 + 1, y0 + h - 1)):
            a = inset(y)
            xe = int(round(x_l + a)) - 1 if side < 0 else int(round(x_r - a)) + 1
            ln = 3 + (k * 7) % 3 + (1 if y > y0 + h // 2 else 0)
            for j in range(ln):
                x = xe + side * j
                yo = y + (1 if j >= ln - 1 and k % 3 == 0 else 0)
                if 0 < x < W - 1 and 0 < yo < H - 1:
                    cv.px(x, yo, 'indigo3' if (k + j) % 2 == 0 else 'indigo2')
            if k % 4 == 1:
                cv.px(xe, y, 'indigo1')                                           # a knot
    return K.outline(cv, 2, 1)


@remake('tea_runner', 'none', 'Indigo cotton tea mat: sashiko seigaiha waves, hemmed edges, a worn pale patch, a '
        'darned repair, a tea ring and fringed ends')
def tea_runner():
    return runner_art()
