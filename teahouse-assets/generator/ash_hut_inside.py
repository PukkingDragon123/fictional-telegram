"""Inside the Ashwood lumber hut: the woodcutter's shop.

A room of ash logs seen straight on, one vanishing point (like the teahouse's rooms): the back wall
of warm-lit logs, the side walls running toward you, a floor of wide planks, the ceiling's beams.
On the left the iron stove with its fire, firewood stacked by it, a rack of sawn planks; under the
window onto the misty forest, crates and baskets of mushrooms; shelves of syrup bottles glowing
amber and violet, bark curls and bundles, carved bowls and spirit charms; the woodcutter's tools on
their pegs; a slate of prices in runes; a woven rug; the counter in front with a balance scale and
a cash tin; silence root drying from the beam; the door to the yard in the right wall.

    python3 ash_hut_inside.py OUT_DIR
"""
import math
import os
import random
import sys

import numpy as np

import ash_palette as AP
from pixel import Canvas, PAL, RAMPS, LOOKUP, step, text
import woodgrain as WG
import ash_kit as K
from ash_kit import (N, FPS, tone, hsh, outlined, stamp_canvas, clump_canvas, spray_canvas, group_canvas, warm,
                     char_timber, ash_planks, wind, sway)
import ash_props as PR

W, H = 640, 360
VP = (320, 150)                       # the vanishing point
BACK = (56, 24, 584, 250)             # the back wall: x0, y0, x1, y1
LOG = 7                               # a log's height on the back wall


def _name(rgb):
    return K.name_step.__globals__['LOOKUP'].get(tuple(int(v) for v in rgb[:3]))


def nm_of(cv, x, y):
    hit = LOOKUP.get(cv.get(x, y)[:3])
    return f'{hit[0]}{hit[1]}' if hit else None


LOG_PROF = [5, 5, 4, 4, 3, 3, 1]      # a log's rows, top to bottom (ashsoil steps): lit top, shaded under, chink


def room(rng):
    """The shell: back wall, side walls, floor, ceiling, all in warm lamp-lit greys."""
    cv = Canvas(W, H)
    x0, y0, x1, y1 = BACK
    vx, vy = VP
    # back wall: logs
    for y in range(y0, y1):
        k = (y1 - 1 - y) % LOG
        t = LOG_PROF[LOG - 1 - k]
        for x in range(x0, x1):
            cv.px(x, y, tone('ashsoil', t))
    for y in range(y0, y1):                         # checks and knots along the logs
        if (y1 - 1 - y) % LOG == 3:
            x = x0 + int(hsh(y, 1) * 40)
            while x < x1 - 10:
                if hsh(x, y, 2) < 0.5:
                    for k in range(int(4 + hsh(x, y) * 8)):
                        cv.px(x + k, y, 'ashsoil2')
                x += 30 + int(hsh(y, x) * 40)
    # side walls: the same logs, running to the vanishing point
    for side in (-1, 1):
        xe = x0 if side < 0 else x1
        for x in (range(0, x0) if side < 0 else range(x1, W)):
            for y in range(0, H):
                dx = (x - vx) / (xe - vx)          # > 1 nearer than the back wall
                if dx <= 0:
                    continue
                yt = vy + (y0 - vy) * dx
                yb = vy + (y1 - vy) * dx
                if not (yt <= y < yb):
                    continue
                v = (y - vy) / dx                   # the height on the back wall's scale
                k = int(math.floor((y1 - 1 - (vy + v)) )) % LOG
                t = LOG_PROF[LOG - 1 - k] - (1 if side > 0 else 0)
                cv.px(x, y, tone('ashsoil', t))
    # floor: wide planks running to the vanishing point, joints staggered
    for y in range(y1, H):
        dy = (y - vy) / (y1 - vy)
        for x in range(W):
            u = (x - vx) / dy                       # position across, on the back wall's scale
            b = math.floor(u / 18.0)
            f = u / 18.0 - b
            depth = 1.0 / dy
            jt = math.floor(depth * 9 + hsh(b, 3) * 3)
            c = 4 if hsh(b, jt) > 0.3 else 3
            if f < 0.06 * dy ** 0.3 + 0.02:
                c = 1
            elif f < 0.14:
                c += 1
            if abs((depth * 9 + hsh(b, 3) * 3) - jt) < 0.06 * dy:
                c = 2
            cv.px(x, y, tone('ashsoil', c))
    # ceiling: dark boards and two beams across
    for y in range(0, y0):
        dy = (vy - y) / (vy - y0)
        for x in range(W):
            u = (x - vx) / dy
            if abs(u) > (x1 - vx) * 1.0 + 0.5 and False:
                continue
            b = math.floor(u / 14.0)
            c = 1 if (u / 14.0 - b) < 0.1 else 2
            cv.px(x, y, tone('ashsoil', c))
    for (by, bh) in ((y0 - 9, 9), (6, 12)):
        for y in range(by, by + bh):
            for x in range(W):
                t = (y - by) / bh
                cv.px(x, y, 'ashsoil4' if t < 0.2 else ('ashsoil3' if t < 0.7 else 'ashsoil1'))
    # the corners: a dark seam where the walls meet
    for y in range(y0, y1):
        cv.px(x0, y, 'ashsoil1'); cv.px(x1 - 1, y, 'ashsoil1')
    for x in range(x0, x1):
        cv.px(x, y1, 'ashsoil1'); cv.px(x, y1 + 1, 'ashsoil2')
    return cv


def lamp_light(cv, lights=None, amb=-1):
    """The lamps warm the middle of the room; the edges and the far corners sink a step, on a
    hand-wavy edge (no gradients, no dither)."""
    for y in range(H):
        for x in range(W):
            edge_l = 34 + 6 * math.sin(y / 23.0)
            edge_r = W - 34 - 6 * math.sin(y / 19.0 + 1.0)
            top = 16 + 3 * math.sin(x / 31.0)
            if x < edge_l or x > edge_r or y < top:
                cv.shift(x, y, amb)


def window(cv, x0, y0, x1, y1, rng):
    """The window onto the misty forest: pale mist, trunks fading into it, a frame of planks, curtains."""
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = (y - y0) / (y1 - y0)
            cv.px(x, y, 'mist5' if t < 0.45 else ('mist4' if t < 0.8 else 'mist3'))
    for (tx, tw, c) in ((x0 + 8, 4, 'mist3'), (x0 + 26, 6, 'mist2'), (x0 + 46, 3, 'mist3'), (x0 + 58, 5, 'mist2')):
        for y in range(y0, y1):
            off = int(round(1.2 * math.sin(y / 9.0 + tx)))
            for x in range(tx + off, tx + off + tw):
                if x0 <= x < x1:
                    cv.px(x, y, c if x > tx + off else 'mist4')
    for x in range(x0, x1):                                   # far undergrowth at the window's foot
        if (x // 3) % 2 == 0:
            cv.px(x, y1 - 1, 'mist1'); cv.px(x, y1 - 2, 'mist2')
    # mullions and frame
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2
    for y in range(y0, y1):
        cv.px(mx, y, 'ashsoil2'); cv.px(mx + 1, y, 'ashsoil4')
    for x in range(x0, x1):
        cv.px(x, my, 'ashsoil2'); cv.px(x, my + 1, 'ashsoil4')
    for k in range(3):
        for x in range(x0 - 3 + k, x1 + 3 - k):
            cv.px(x, y0 - 3 + k, ('ashsoil5', 'ashsoil4', 'ashsoil2')[k])
            cv.px(x, y1 + k, ('ashsoil6', 'ashsoil4', 'ashsoil2')[k])
        for y in range(y0 - 3, y1 + 3):
            cv.px(x0 - 3 + k, y, ('ashsoil5', 'ashsoil4', 'ashsoil2')[k])
            cv.px(x1 + 2 - k, y, ('ashsoil2', 'ashsoil3', 'ashsoil4')[k])
    # mistberry-dyed curtains, gathered at the sides with a tie
    for side in (0, 1):
        cx0 = x0 - 6 if side == 0 else x1 - 6
        for y in range(y0 - 6, y1 + 6):
            t = (y - y0 + 6) / (y1 - y0 + 12)
            wdt = int(12 - 7 * math.sin(math.pi * min(1.0, t * 1.6)) ** 0.6) if t < 0.62 else int(5 + (t - 0.62) * 22)
            for k in range(wdt):
                x = cx0 + (k if side == 0 else 12 - k)
                fold = (k + (y // 4)) % 4
                c = 'mistberry3' if fold == 0 else ('mistberry2' if fold < 3 else 'mistberry1')
                if k == 0:
                    c = 'mistberry4' if side == 0 else 'mistberry1'
                cv.px(x, y, c)
        ty = y0 + int((y1 - y0) * 0.6)
        for k in range(6):
            cv.px(cx0 + (k if side == 0 else 12 - k), ty, 'paper3' if k % 2 else 'paper1')
    # a rod
    for x in range(x0 - 9, x1 + 9):
        cv.px(x, y0 - 7, 'ashsoil5'); cv.px(x, y0 - 6, 'ashsoil2')


def shelves(cv, x0, x1, ys):
    """Three plank shelves on carved brackets."""
    for y in ys:
        for x in range(x0 - 3, x1 + 3):
            cv.px(x, y, 'ashsoil6'); cv.px(x, y + 1, 'ashsoil4'); cv.px(x, y + 2, 'ashsoil2')
        for bx in (x0 + 4, x1 - 6, (x0 + x1) // 2):
            for k in range(6):
                for j in range(max(1, 4 - k // 2)):
                    cv.px(bx + j, y + 3 + k, 'ashsoil4' if j == 0 else 'ashsoil2')
            cv.px(bx + 1, y + 5, 'spirit2')
    return cv


def stove(h, glow=1.0):
    """A cast iron box stove on bowed legs: a lit rim round its top, a kettle on it, the door's grille
    showing the fire, an ash pan, the pipe rising out of the picture."""
    w = int(h * 0.62)
    cv = Canvas(w, h)
    pipe_h = int(h * 0.42)
    body_top, body_bot = pipe_h + 6, int(h * 0.9)
    # the pipe, with a damper ring
    px0 = int(w * 0.58)
    for y in range(0, body_top):
        for k in range(7):
            c = 'ash3' if k == 0 else ('char2' if k < 5 else 'char1')
            if k == 1:
                c = 'ash2'
            cv.px(px0 + k, y, c)
        if y == int(pipe_h * 0.5) or y == int(pipe_h * 0.5) + 1:
            for k in range(-1, 8):
                cv.px(px0 + k, y, 'ash4' if y == int(pipe_h * 0.5) else 'char0')
    # the body
    m = np.zeros((h, w), bool)
    m[body_top:body_bot, 3:w - 3] = True
    PR._paint(m, PR.IRON, cv, profile='flat', R=5)
    for x in range(1, w - 1):                                  # the top's rim
        cv.px(x, body_top - 1, 'ash5'); cv.px(x, body_top, 'ash3'); cv.px(x, body_top + 1, 'char0')
    for (x, k) in ((4, 0), (w - 7, 1)):                        # bowed legs
        for y in range(body_bot, h):
            t = (y - body_bot) / max(1, h - body_bot)
            xx = x + int(round((-1 if k == 0 else 1) * t * 2))
            cv.px(xx, y, 'ash3' if k == 0 else 'char2'); cv.px(xx + 1, y, 'char1')
    # the door and its grille, the fire behind it
    dx0, dx1 = int(w * 0.2), int(w * 0.8)
    dy0, dy1 = body_top + int((body_bot - body_top) * 0.22), body_top + int((body_bot - body_top) * 0.72)
    for y in range(dy0, dy1):
        for x in range(dx0, dx1):
            u, v = (x - dx0) / (dx1 - dx0), (y - dy0) / (dy1 - dy0)
            g = (1 - abs(u - 0.5) * 1.7) * (0.35 + 0.65 * v) * glow
            c = 'lamp5' if g > 0.6 else ('lamp4' if g > 0.42 else ('lamp3' if g > 0.25 else 'lamp1'))
            if (x - dx0) % 4 == 3:
                c = 'char1'
            cv.px(x, y, c)
    for x in range(dx0 - 2, dx1 + 2):
        cv.px(x, dy0 - 2, 'ash4'); cv.px(x, dy0 - 1, 'char1'); cv.px(x, dy1, 'char0'); cv.px(x, dy1 + 1, 'ash2')
    for y in range(dy0 - 2, dy1 + 2):
        cv.px(dx0 - 2, y, 'ash4'); cv.px(dx0 - 1, y, 'char1'); cv.px(dx1, y, 'char0'); cv.px(dx1 + 1, y, 'ash2')
    cv.px(dx1 + 2, (dy0 + dy1) // 2, 'ash6'); cv.px(dx1 + 3, (dy0 + dy1) // 2, 'ash4')
    # the ash pan below, a glow at its lip
    for x in range(dx0, dx1):
        cv.px(x, dy1 + 4, 'ash3'); cv.px(x, dy1 + 5, 'char1')
        if x % 3 == 0:
            cv.px(x, dy1 + 3, 'lamp1')
    # the kettle on top
    kt = PR.kettle(int(w * 0.42))
    cv.blit(kt, 4, body_top - kt.h + 1)
    return cv


def counter(w, h):
    """The shop counter: a thick slab of ash over a front of upright planks, a carved rail."""
    cv = Canvas(w, h)
    top = 8
    for y in range(top):
        for x in range(w):
            t = y / top
            c = 'ashsoil6' if y == 0 else ('ashsoil5' if t < 0.55 else 'ashsoil4')
            if y == top - 2:
                c = 'ashsoil6'
            if y == top - 1:
                c = 'ashsoil3'
            cv.px(x, y, c)
    WG.grain_pass(cv, 0, 1, w, top - 2, 'h', seed=12.0, board=top - 3, contrast=0.5, ramps=('ashsoil',))
    x = 2
    rng = random.Random(4)
    while x < w - 2:
        pw = rng.choice((7, 8, 9))
        for y in range(top, h):
            for k in range(min(pw, w - 2 - x)):
                c = 'ashsoil4' if k > 0 else 'ashsoil2'
                if k == 1:
                    c = 'ashsoil5'
                cv.px(x + k, y, c)
        x += pw
    WG.grain_pass(cv, 2, top, w - 2, h, 'v', seed=13.0, board=8, contrast=0.5, ramps=('ashsoil',))
    for y in range(top, h):                                    # the posts at the ends
        for x in (0, 1, w - 2, w - 1):
            cv.px(x, y, 'char2' if x in (0, w - 2) else 'char1')
    rail = top + 6
    for x in range(2, w - 2):
        cv.px(x, rail, 'ashsoil6'); cv.px(x, rail + 1, 'ashsoil3')
        if x % 12 == 6:
            cv.px(x, rail + 3, 'spirit2'); cv.px(x, rail + 4, 'spirit1')
    return cv


def scale(w):
    """A balance scale of dark wood and brass pans: a post, a beam, two pans on cords."""
    h = int(w * 0.85)
    cv = Canvas(w, h)
    cx = w // 2
    for y in range(3, h - 3):
        cv.px(cx, y, 'ashsoil5'); cv.px(cx + 1, y, 'ashsoil3')
    for x in range(cx - 4, cx + 6):
        cv.px(x, h - 3, 'ashsoil5'); cv.px(x, h - 2, 'ashsoil3'); cv.px(x, h - 1, 'ashsoil1')
    for x in range(2, w - 2):
        cv.px(x, 3, 'ashsoil6' if x < cx else 'ashsoil5'); cv.px(x, 4, 'ashsoil2')
    cv.px(cx, 1, 'gold3'); cv.px(cx + 1, 1, 'gold2'); cv.px(cx, 2, 'gold2')
    for side in (0, 1):
        px = 3 if side == 0 else w - 4
        py = int(h * 0.55) + (1 if side == 0 else -1)
        cv.line(px, 5, px - 2, py - 1, 'paper1'); cv.line(px, 5, px + 2, py - 1, 'paper1')
        for x in range(px - 4, px + 5):
            cv.px(x, py, 'gold3' if x < px else 'gold2')
            cv.px(x, py + 1, 'gold1')
        if side == 0:                                          # a pinch of mistberries in one pan
            cv.px(px - 1, py - 1, 'mistberry3'); cv.px(px, py - 1, 'mistberry2'); cv.px(px + 1, py - 1, 'mistberry3')
    return cv


def cash_tin(w):
    """A dented tin box, its lid propped open, a few coins catching the light."""
    h = int(w * 0.75)
    cv = Canvas(w, h)
    lid_h = int(h * 0.4)
    for y in range(lid_h):                                     # the open lid, leaning back
        for x in range(1 + (lid_h - y) // 3, w - 1 - (lid_h - y) // 3):
            cv.px(x, y, 'ash5' if y < 2 else 'ash4')
        cv.px(1 + (lid_h - y) // 3, y, 'ash6')
    for y in range(lid_h, h):
        for x in range(w):
            c = 'ash4' if y > lid_h + 1 else 'ash6'
            if x == 0:
                c = 'ash5'
            if x == w - 1 or y == h - 1:
                c = 'ash2'
            cv.px(x, y, c)
    for (x, y) in ((3, lid_h), (5, lid_h), (4, lid_h - 1), (8, lid_h)):
        if x < w - 1:
            cv.px(x, y, 'gold3'); cv.px(x + 1, y, 'gold2')
    cv.px(w // 2, lid_h + 3, 'spirit3')                        # the rune of the house on the tin
    return cv


def rug(cv, rng):
    """A woven rug on the floor in perspective: mistberry and ash stripes, a spirit eye in the middle."""
    vx, vy = VP
    for y in range(262, 345):
        dy = (y - vy) / (BACK[3] - vy)
        for x in range(W):
            u = (x - vx) / dy
            d = 1.0 / dy
            if not (-70 <= u <= 70 and 0.5 <= d <= 0.8):
                continue
            band = int(abs(u) / 12)
            c = ['ashsoil3', 'mistberry1', 'ashsoil4', 'ashsoil3', 'mistberry2', 'ashsoil4'][band % 6]
            if abs(d - 0.5) < 0.02 or abs(d - 0.8) < 0.025 or abs(abs(u) - 70) < 3:
                c = 'paper2' if (x + y) % 2 else 'paper1'
            eu, ed = u / 24.0, (d - 0.65) / 0.06
            r = eu * eu + ed * ed
            if r < 1.0:
                c = 'ash5' if r > 0.45 else ('spirit2' if r > 0.12 else 'spirit0')
            cv.px(x, y, c)


def price_board(w, h):
    """A slate in an ash frame: the goods and their prices in chalk runes."""
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            c = 'char2' if (x + y) % 7 else 'char1'
            if x < 3 or y < 3 or x >= w - 3 or y >= h - 3:
                c = 'ashsoil5' if (x < 2 or y < 2) else ('ashsoil3' if (x >= w - 2 or y >= h - 2) else 'ashsoil4')
            cv.px(x, y, c)
    lines = ['BARK 4', 'SYRUP 9', 'WOOD 3', 'CAPS 5']
    for i, s in enumerate(lines):
        if 5 + i * 7 + 5 < h - 3:
            text(cv, 5, 5 + i * 7, s, 'mist5')
    for x in range(5, w - 6, 9):                               # a chalk smudge or two
        cv.px(x + 3, h - 5, 'mist2')
    return cv


def plank_rack(w, h):
    """Sawn planks leaning in a rack against the wall."""
    cv = Canvas(w, h)
    n = max(3, w // 5)
    for i in range(n):
        x0 = 2 + i * (w - 4) // n
        lean = 3 + i % 2
        for y in range(h):
            t = y / h
            x = int(x0 + lean * (1 - t))
            for k in range(4):
                c = 'ash6' if k == 0 else ('ash5' if k < 3 else 'ash3')
                cv.px(x + k, y, c)
        cv.px(x0 + lean, 0, 'ash7')
    for y in (int(h * 0.3), int(h * 0.75)):                    # the rack's rails
        for x in range(w):
            cv.px(x, y, 'ashsoil5'); cv.px(x, y + 1, 'ashsoil2')
    return cv


def root_bundle(h):
    """Silence root hung to dry: a fistful of pale roots tied at the top, rootlets trailing."""
    w = max(7, h // 2)
    cv = Canvas(w, h)
    for k in range(5):
        x = 1 + k * (w - 2) // 5
        for y in range(3, h - (k % 3)):
            xx = x + int(round(math.sin(y * 0.4 + k) * 0.7))
            cv.px(xx, y, 'silroot4' if k < 3 else 'silroot3')
            if k == 0:
                cv.px(xx - 1, y, 'silroot5')
    for x in range(w):
        cv.px(x, 3, 'spirit3' if x % 2 else 'spirit2')
    cv.px(w // 2, 0, 'paper2'); cv.px(w // 2, 1, 'paper2'); cv.px(w // 2, 2, 'paper1')
    return cv


def side_door(cv):
    """The door to the yard in the right wall, in perspective: upright planks with dark seams in a
    frame, a ledge across, a rope pull."""
    vx, vy = VP
    x1 = BACK[2]
    xa, xb = x1 + 6, x1 + 40
    for x in range(xa - 3, xb + 3):
        dx = (x - vx) / (x1 - vx)
        top = vy + (BACK[1] + 62 - vy) * dx
        bot = vy + (BACK[3] - vy) * dx
        for y in range(int(top) - 3, int(bot)):
            frame = x < xa or x >= xb or y < int(top)
            if frame:
                c = 'ashsoil5' if x < xa - 1 or y < int(top) - 2 else 'ashsoil2'
            else:
                k = (x - xa) % 7
                c = 'ash5' if k == 1 else ('ash2' if k == 0 else ('ash4' if k < 5 else 'ash3'))
                ly = vy + (BACK[1] + 120 - vy) * dx
                if abs(y - ly) < 2:
                    c = 'ash6' if y < ly else 'ash3'
            cv.px(x, y, c)
    xm = xb - 8
    dx = (xm - vx) / (x1 - vx)
    yh = int(vy + (BACK[1] + 150 - vy) * dx)
    for k, c in enumerate(('paper3', 'paper2', 'paper2', 'paper1', 'paper1')):
        cv.px(xm + (k % 2), yh + k, c)


SHELF_X = (196, 452)
SHELF_Y = (74, 122, 170, 218)


def shelf_unit(cv, x0, x1, ys):
    """A tall shelving unit of ash: charred uprights, four plank shelves, a carved board on top."""
    top, bot = ys[0] - 40, ys[-1] + 4
    for x in (x0 - 6, x1 + 2):
        char_timber(cv, x, x + 4, top, BACK[3], 'v', seed=x)
    for y in ys:
        for x in range(x0 - 2, x1 + 2):
            cv.px(x, y, 'ashsoil6'); cv.px(x, y + 1, 'ashsoil4'); cv.px(x, y + 2, 'ashsoil2')
        for x in range(x0 - 2, x1 + 2):                     # the shadow the shelf throws on the wall
            p = cv.get(x, y + 3)
            if p[3]:
                cv.px(x, y + 3, step(p[:3], -1))
    for x in range(x0 - 6, x1 + 6):                         # the crown board with a carved run of spirit marks
        for k in range(5):
            cv.px(x, top - 5 + k, ('ashsoil6', 'ashsoil5', 'ashsoil4', 'ashsoil4', 'ashsoil2')[k])
        if x % 10 == 0:
            cv.px(x, top - 3, 'spirit2'); cv.px(x + 1, top - 3, 'spirit3')


def build_inside():
    rng = random.Random(3)
    sh = room(rng)
    x0, y0, x1, y1 = BACK
    window(sh, 84, 62, 168, 138, rng)
    shelf_unit(sh, SHELF_X[0], SHELF_X[1], SHELF_Y)
    side_door(sh)
    pb = outlined(price_board(84, 38))
    sh.blit(pb, 474, 42)
    # pegs and tools on the back wall
    tools = [(PR.axe(46, 1), 474, 100), (PR.saw(58, 2), 504, 96), (PR.drawknife(44, 3), 508, 142), (PR.axe(36, 4), 554, 104)]
    for (spr, x, y) in tools:
        sh.px(x + spr.w // 2, y - 3, 'ashsoil6'); sh.px(x + spr.w // 2 + 1, y - 3, 'ashsoil3')
        sh.px(x + spr.w // 2, y - 2, 'ashsoil3')
        sh.blit(outlined(spr), x, y)
    coil = Canvas(16, 16)
    for r_ in (6.5, 4.5):
        for k in range(60):
            a_ = k / 60 * 2 * math.pi
            coil.px(int(8 + r_ * math.cos(a_)), int(8 + r_ * math.sin(a_) * 0.9), 'paper3' if math.sin(a_) < 0 else 'paper1')
    sh.blit(outlined(coil), 548, 150)
    rug(sh, rng)
    lamp_light(sh)
    items = []

    def put(spr, x, y, hid=None, z=None):
        o = outlined(spr)
        items.append((z if z is not None else y + o.h, x, y, o, hid))
    sx0, sx1 = SHELF_X
    s1, s2, s3, s4 = SHELF_Y
    # shelf 1: bottles of syrup
    for i in range(9):
        b = PR.syrup_bottle(26 + (i % 3 == 1) * 3, seed=i)
        put(b, sx0 + 2 + i * 28, s1 - b.h, 'ash_syrup_bottle')
    # shelf 2: jars of syrup, a jar of lantern caps
    for i in range(7):
        j = PR.syrup_jar(20 + (i % 2) * 2, seed=i)
        put(j, sx0 + 2 + i * 26, s2 - j.h, 'ash_syrup_jar')
    lc = PR.mushroom(22, 'lantern_cap', seed=2)
    put(lc, sx0 + 2 + 7 * 26 + 6, s2 - lc.h, 'lantern_cap')
    lc = PR.mushroom(18, 'lantern_cap', seed=3)
    put(lc, sx0 + 2 + 7 * 26 + 30, s2 - lc.h, 'lantern_cap')
    # shelf 3: bark - bundles of ash bark, charred bark, heartbark
    for i, (kind, hid) in enumerate((('ash', 'ash_bark'), ('ash', 'ash_bark'), ('char', 'charred_bark'), ('char', 'charred_bark'),
                                     ('heart', 'heartbark'), ('heart', 'heartbark'))):
        b = PR.bark_bundle(36, 20, kind, seed=i)
        put(b, sx0 + 2 + i * 42, s3 - b.h, hid)
    # shelf 4: carved bowls and spirit charms
    for i in range(3):
        bw = PR.carved_bowl(30, seed=i)
        put(bw, sx0 + 2 + i * 36, s4 - bw.h, 'carved_bowl')
    for i in range(5):
        c = PR.spirit_charm(24, seed=i)
        put(c, sx0 + 112 + i * 28, s4 - c.h, 'spirit_charm')
    # under the window: a bench of mushroom crates and baskets
    for x in range(70, 192):
        for k, c in enumerate(('ashsoil6', 'ashsoil4', 'ashsoil2')):
            sh.px(x, 196 + k, c)
    for x in (74, 186):
        for y in range(199, 236):
            sh.px(x, y, 'ashsoil4'); sh.px(x + 1, y, 'ashsoil2')
    put(PR.crate(40, 28, fill=PR.fill_mushrooms('ghostgill')), 72, 168, 'ghostgill', z=200)
    put(PR.basket(40, 22, fill=PR.fill_mushrooms('lantern_cap')), 116, 174, 'lantern_cap', z=200)
    put(PR.crate(34, 26, fill=PR.fill_mushrooms('ashpuff')), 156, 170, 'ashpuff', z=200)
    put(PR.basket(44, 20, fill=PR.fill_mushrooms('ashpuff')), 92, 226, 'ashpuff', z=262)
    slab = PR.log_round(40, 12, 'ash', 3)
    sl = Canvas(42, 30)
    sl.blit(slab, 0, 17); sl.blit(PR.mushroom(18, 'violet_ear', 2), 6, 0); sl.blit(PR.mushroom(16, 'violet_ear', 5), 22, 4)
    put(sl, 140, 220, 'violet_ear', z=262)
    # the stove, firewood stacked by it, planks in a rack in the corner
    for y in range(10, 152):                                 # the stovepipe up through the ceiling
        for k, c in enumerate(('ash3', 'ash2', 'char2', 'char2', 'char2', 'char1', 'char1')):
            sh.px(56 + k, y, c)
        if y in (60, 61, 118, 119):
            for k in range(-1, 8):
                sh.px(56 + k, y, 'ash4' if y % 2 == 0 else 'char0')
    put(stove(150), 2, 150, None, z=300)
    for i, (x, y) in enumerate(((92, 268), (124, 266), (106, 246), (60, 290))):
        fb = PR.firewood_bundle(32, 24, seed=i)
        put(fb, x, y, 'firewood_bundle', z=300 + i)
    put(plank_rack(36, 84), 160, 158, 'ash_planks', z=256)
    # the counter, and what sits on it
    ct = counter(250, 84)
    put(ct, 384, 268, None, z=360)
    put(scale(44), 396, 232, None, z=361)
    put(cash_tin(20), 446, 254, None, z=361)
    put(PR.basket(32, 16, fill=PR.fill_berries), 474, 256, 'mistberry', z=362)
    put(PR.mistberry_cluster(22, 22, 3), 510, 250, 'mistberry', z=362)
    put(PR.silence_root(38, 18, 4), 536, 254, 'silence_root', z=362)
    put(PR.bark_bundle(34, 16, 'ash', 9), 584, 256, 'ash_bark', z=362)
    # silence root drying from the beam
    for i, x in enumerate((176, 194, 212, 586, 604)):
        rb = root_bundle(30 + (i % 2) * 6)
        put(rb, x, 14, 'silence_root', z=20)
    items.sort(key=lambda it: it[0])
    goods = Canvas(W, H)
    hot = {}
    for (z, x, y, spr, hid) in items:
        goods.blit(spr, x, y)
        if hid:
            hot.setdefault(hid, []).append([x, y, spr.w, spr.h])
    return sh, goods, hot


def anim_layers(sh, goods):
    """The stove's fire breathing (its glow on the floor), the lanterns flickering, the syrup on the
    top shelf glowing and fading, motes turning in the window's light."""
    frames = {'stove_glow': [], 'lanterns': [], 'syrup_glow': [], 'motes': []}
    for f in range(N):
        t = 2 * math.pi * f / N
        a = Canvas(W, H)
        g = 0.75 + 0.25 * math.sin(t * 7) * math.sin(t * 3 + 1)
        st = outlined(stove(150, glow=g))
        a.blit(st, 2, 150)
        # firelight on the floor in front of the stove
        for y in range(300, 340):
            for x in range(0, 130):
                d = math.hypot((x - 50) / 2.6, y - 304)
                if d < 14 * g and goods.a[y, x, 3] == 0:
                    p = sh.get(x, y)
                    if p[3]:
                        a.px(x, y, step(p[:3], 1))
        frames['stove_glow'].append(a.a)
        a = Canvas(W, H)
        for i, (lx, ly) in enumerate(((300, 22), (440, 22))):
            fl = 0.85 + 0.15 * math.sin(t * 9 + i * 2.0) * math.sin(t * 4 + i)
            sx = int(round(0.6 * math.sin(t * 2 + i)))
            a.line(lx, 14, lx + sx, ly, 'paper1')
            a.blit(outlined(PR.lantern(14, lit=fl)), lx + sx - 5, ly)
        frames['lanterns'].append(a.a)
        a = Canvas(W, H)
        k = math.sin(t * 2)
        reg = goods.a[40:124, 196:452].copy()
        if k > 0.3:
            for c_lo, c_hi in (('lamp3', 'lamp4'), ('spirit1', 'spirit2')):
                mm = np.all(reg[..., :3] == PAL[c_lo], -1)
                reg[mm, :3] = PAL[c_hi]
        a.a[40:124, 196:452] = reg
        frames['syrup_glow'].append(a.a)
        a = Canvas(W, H)
        for j in range(6):                     # motes drifting down the window's light
            ph = (f / N + j / 6.0) % 1.0
            x = int(104 + j * 7 + 6 * math.sin(2 * math.pi * (ph * 2 + j * 0.3)))
            y = int(140 + ph * 60)
            a.px(x, y, 'mist6' if j % 2 else 'lamp5')
        frames['motes'].append(a.a)
    return frames


def export_inside(out_dir):
    sh, goods, hot = build_inside()
    fr = anim_layers(sh, goods)
    layers = [
        dict(name='00_room', frames=sh.a, note='walls, floor, ceiling, window, shelves, tools, rug'),
        dict(name='01_stove_glow', frames=fr['stove_glow'], fps=FPS),
        dict(name='02_goods', frames=goods.a, note='every sellable thing; hotspots in shop.json'),
        dict(name='03_syrup_glow', frames=fr['syrup_glow'], fps=FPS),
        dict(name='04_lanterns', frames=fr['lanterns'], fps=FPS),
        dict(name='05_motes', frames=fr['motes'], fps=FPS),
    ]
    extra = {'hotspot_rects': hot,
             'doors': [{'id': 'out', 'to': 'outside', 'rect': [250, 330, 120, 28], 'label': 'Out to the clearing'},
                       {'id': 'yard_door', 'to': 'backyard', 'rect': [588, 60, 40, 220], 'label': 'Out to the yard'}],
             'counter_top_y': 270, 'shopkeeper_spot': [470, 236]}
    rec, comps = K.export_scene(out_dir, 'inside', layers, extra)
    return rec, comps


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                                                              'ashwood_forest', 'hut', 'inside')
    export_inside(out)
