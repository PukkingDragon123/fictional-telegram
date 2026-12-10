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
    """Black raku bowl, a hand-pinched rim, thick glossy glaze with a run and a red
    kiln flush, the unglazed foot, a kintsugi repair, frothy matcha seen from above."""
    rng = random.Random(3366)
    W, H = 44, 30
    cv = Canvas(W, H)
    cx, ytop, ybot, ry = 22.0, 8.0, 23.2, 5.4
    hw = lambda t: 19.6 - 2.8 * t ** 1.7 + 0.35 * math.sin(t * 9)
    m, v, u = K.vessel(H, W, cx, ytop, ybot, hw, ry)
    yy, xx = K.grid(H, W)
    K.snap(cv, m, v, RAKU, [0.3, 0.44, 0.6, 0.8, 1.0])
    # foot ring (kodai): unglazed red clay, set in under the bowl
    foot = K.ell(H, W, cx + 0.5, ybot + 2.6, 7.8, 2.6) & ~m & (yy > ybot)
    fv = 0.5 + 0.5 * np.clip(-(xx + 0.5 - cx) / 8, -1, 1)
    K.snap(cv, foot, fv, ['copper0', 'copper1', 'copper2'], [0.35, 0.7])
    K.put(cv, foot & ~K.sh(foot, 0, -1) & (xx > cx - 6), 'copper0')
    # red kiln flush low on the lit side
    flush = m & K.ell(H, W, cx - 11, ybot - 3, 6.5, 4.2) & (v > 0.38)
    K.put(cv, flush & (v > 0.62), 'red2'); K.put(cv, flush & (v <= 0.62), 'red1')
    # glaze run: a thick drip with a glassy bead at its end
    for y in range(int(ytop + 5), int(ytop + 13)):
        cv.px(int(cx + 7), y, 'stone1'); cv.px(int(cx + 8), y, 'stone0')
    cv.px(int(cx + 7), int(ytop + 13), 'stone2'); cv.px(int(cx + 8), int(ytop + 13), 'stone1')
    cv.px(int(cx + 7), int(ytop + 14), 'stone1')
    cv.px(int(cx + 7), int(ytop + 6), 'stone3')
    # wet highlight: the window caught in the black glaze, curving with the wall
    for y in range(int(ytop + 4), int(ybot - 2)):
        x = int(round(cx - 13.2 + (y - ytop) * 0.18))
        if m[y, x]:
            cv.px(x, y, 'stone3' if y < ytop + 10 else 'stone2')
    for y in range(int(ytop + 5), int(ytop + 9)):
        cv.px(int(round(cx - 11.2 + (y - ytop) * 0.18)), y, 'stone2')
    # pinholes in the raku glaze
    for (px_, py_) in ((14, 13), (26, 17), (18, 19), (30, 13), (11, 17)):
        if m[py_, px_]:
            cv.px(px_, py_, 'stone2' if v[py_, px_] > 0.5 else 'stone0')
    # kintsugi: an old crack mended with gold, running down from the rim
    crack = [(29, 11), (29, 12), (30, 13), (30, 14), (29, 15), (30, 16), (31, 17), (31, 18), (30, 19)]
    for (px_, py_) in crack:
        cv.px(px_, py_, 'gold2')
    cv.px(29, 12, 'gold4'); cv.px(30, 14, 'gold3'); cv.px(31, 17, 'gold3'); cv.px(31, 19, 'gold1')
    # rim: pinched by hand, thick, catching the light along the near edge
    rx = hw(0) + 0.3
    outer = K.ell(H, W, cx, ytop, rx, ry)
    wav = 0.45 * np.sin((xx + 0.5 - cx) / rx * 5.0 + 1.3)
    inner = K.ell(H, W, cx, ytop + 0.3 + wav * 0.3, rx - 2.0, ry - 1.3)
    lip = outer & ~inner
    K.put(cv, lip, 'stone1')
    K.put(cv, lip & (yy + 0.5 > ytop) & (xx + 0.5 < cx + 6), 'stone2')           # near lip, lit
    K.put(cv, lip & (yy + 0.5 > ytop + 1.5) & (xx + 0.5 < cx - 3), 'stone3')
    K.put(cv, lip & (yy + 0.5 < ytop - 2.0) & (xx + 0.5 > cx - 10), 'ink1')     # far lip, the top seen edge-on
    # inside: back wall in deep shade, then the matcha
    K.put(cv, inner, 'ink')
    tea = inner & K.ell(H, W, cx + 0.3, ytop + 1.4, rx - 2.4, ry - 1.9)
    K.put(cv, tea, 'leaf3')
    K.put(cv, tea & (yy + 0.5 < ytop + 0.4), 'leaf2')
    froth = tea & K.ell(H, W, cx - 0.6, ytop + 1.8, rx - 5.0, ry - 2.6)
    K.put(cv, froth, 'leaf4')
    K.put(cv, froth & K.ell(H, W, cx - 3.5, ytop + 1.8, 6.5, 1.4), 'leaf5')
    for (dx, dy, c) in ((-9, 1, 'leaf5'), (-6, 2, 'paper4'), (3, 1, 'leaf5'), (6, 2, 'leaf5'), (-1, 3, 'leaf3'),
                        (9, 1, 'leaf4'), (-12, 1, 'leaf4'), (1, 2, 'leaf3'), (5, 3, 'leaf3')):
        if tea[int(ytop + dy), int(cx + dx)]:
            cv.px(int(cx + dx), int(ytop + dy), c)
    # the whisk's swirl left in the froth
    for k in range(9):
        a = 0.5 + k * 0.42
        x, y = cx + 0.5 + math.cos(a) * (2 + k * 0.7), ytop + 2.0 + math.sin(a) * (0.5 + k * 0.17)
        if froth[int(y), int(x)]:
            cv.px(int(x), int(y), 'leaf3')
    K.despeckle(cv)
    return K.outline(cv, 2, 1)


@remake('chawan_matcha', 'contact', 'Black raku tea bowl of frothy matcha: hand-pinched rim, glossy glaze with a run, '
        'pinholes, a red kiln flush and an old crack mended with gold')
def chawan():
    return chawan_art()
