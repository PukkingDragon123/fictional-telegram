"""The bell and the window goat-dragon (room 3), remade.

Ring the brass call bell on the counter and the old goat-dragon rises behind the
bell window (remake_props_room3_wyvern: the same anatomy, script and timing as the
pack's wyvern.py, with clumped fur, cleaner form shading and a bolder outline).

  dragon_bell        anims: idle (1 frame), ring (10 frames, 12 fps)
  dragon_peek        anims: hidden (1 empty frame), peek (one-shot), rest (loop), 10 fps
  dragon_peek_front  the same anims, timed together with dragon_peek
"""
import math
import random
import numpy as np
from pixel import Canvas
import remake_props_room3_kit as K
import remake_props_room3_wyvern as wyvern
from remake_props_room3 import remake
from layout import WIN_BELL

# ---------------------------------------------------------------- the bell
BW, BH = 50, 38


def _bell(press=0, wobble=0, rings=0):
    """A polished brass call bell on a turned wooden base: the dome mirrors the room
    (a window glint, a dark band where it reflects the counter, a warm bounce at its
    foot), tarnish round the base, a small dent; the striker knob on its stem. While
    it rings, the dome shivers and curved lines of sound spread out."""
    cv = Canvas(BW, BH)
    yy, xx = K.grid(BH, BW)
    cx, base_y = 25.0, BH - 7
    # wooden base: a turned disc, a lit bevel on its top edge, the side face in shade
    bm, bv, bu = K.vessel(BH, BW, cx, base_y - 0.2, base_y + 1.4, lambda t: 15.4 - 0.6 * t, 3.0)
    K.snap(cv, bm, bv, ['wood1', 'wood2', 'wood3', 'wood4'], [0.3, 0.55, 0.85])
    top = K.ell(BH, BW, cx, base_y - 0.2, 15.4, 3.0)
    K.put(cv, top, 'wood4'); K.put(cv, top & (xx > cx + 5), 'wood3')
    K.put(cv, top & ~K.sh(top, 0, -1) & (xx < cx + 8), 'wood5')                 # the bevel catching the light
    for (x0_, x1_, y_) in ((int(cx) - 11, int(cx) - 5, base_y + 1), (int(cx) + 3, int(cx) + 9, base_y + 2)):
        for x in range(x0_, x1_):
            if bm[y_, x]:
                cv.px(x, y_, 'wood2')
    # dome: a polished brass dome, steep at its sides
    from shade import lathe_shade
    dx = wobble
    r, dy0 = 12.0, base_y - 1.5 + press
    dome = lathe_shade(25, 14, lambda t: 12.3 * math.sqrt(max(0, 1 - (1 - t) ** 2)),
                       ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], spec=0.0, wobble=0)
    y_top = int(dy0) - 13
    m = np.zeros((BH, BW), bool)
    sub = dome.a[..., 3] > 0
    X0 = int(cx + dx) - 12
    m[y_top:y_top + 14, X0:X0 + 25] = sub
    cv.blit(dome, X0, y_top)
    u = np.clip((xx + 0.5 - (cx + dx)) / 12.3, -1, 1)
    # the room mirrored in the brass: a dark band where it reflects the counter, a warm bounce below it
    band = m & (yy >= dy0 - 4) & (yy <= dy0 - 3) & (u > -0.75)
    K.shift(cv, band, -1)
    K.put(cv, m & (yy == int(dy0)) & (u > -0.6) & (u < 0.5), 'gold2')
    # window glint and a soft second highlight
    gx, gy = int(cx + dx - 5), int(dy0 - 9)
    for (ddx, ddy, c) in ((0, 0, 'white'), (1, 0, 'white'), (0, 1, 'white'), (1, 1, 'gold4'), (-1, 1, 'gold4'),
                          (0, 2, 'gold4'), (2, 0, 'gold4')):
        cv.px(gx + ddx, gy + ddy, c)
    cv.px(int(cx + dx + 6), int(dy0 - 6), 'gold3'); cv.px(int(cx + dx + 7), int(dy0 - 5), 'gold3')
    # tarnish gathered round the foot of the dome, a small dent catching a dark edge
    for (tx, ty, c) in ((-10, -1, 'gold0'), (-9, 0, 'teal0'), (8, -1, 'teal0'), (9, -2, 'gold0'), (10, -1, 'teal0')):
        X_, Y_ = int(cx + dx + tx), int(dy0 + ty)
        if m[Y_, X_]:
            cv.px(X_, Y_, c)
    cv.px(int(cx + dx + 2), int(dy0 - 9), 'gold1'); cv.px(int(cx + dx + 3), int(dy0 - 8), 'gold4')
    rim = K.ell(BH, BW, cx + dx, dy0 + 0.6, 12.8, 1.4) & (yy >= int(dy0))
    K.put(cv, rim, 'gold1'); K.put(cv, rim & (xx < cx + dx - 3), 'gold2'); K.put(cv, rim & (xx > cx + dx + 6), 'gold0')
    # striker: a stem and a knob
    sy = y_top - 5 + press * 2
    for y in range(sy + 2, y_top + 2):
        cv.px(int(cx + dx), y, 'stone3'); cv.px(int(cx + dx) + 1, y, 'stone1')
    km = K.ell(BH, BW, cx + dx + 0.5, sy + 1.0, 3.2, 1.5)
    K.put(cv, km, 'gold2'); K.put(cv, km & (yy < sy + 1) & (xx < cx + dx + 1), 'gold4')
    K.put(cv, km & (yy > sy + 1), 'gold1')
    cv.px(int(cx + dx) - 2, sy, 'white')
    # sound: curved lines spreading out from the dome, each a continuous arc
    for ri in range(rings):
        rad = 15 + ri * 4
        span = 34 - ri * 5
        for sgn in (-1, 1):
            pts = []
            for a in range(-span, span + 1, 4):
                x = cx + sgn * rad * math.cos(math.radians(a)) * 0.92
                y = dy0 - 7 + rad * math.sin(math.radians(a)) * 0.55
                pts.append((x, y))
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                if 1 <= xa < BW - 1 and 1 <= xb < BW - 1:
                    cv.line(xa, ya, xb, yb, 'paper4' if ri < 2 else 'gold3')
    return K.outline(cv, 2, 1)


def bell_frames():
    seq = [(1, 0, 0), (1, 0, 1), (0, 1, 1), (0, -1, 2), (0, 1, 2), (0, -1, 3), (0, 1, 3), (0, 0, 2), (0, 0, 1), (0, 0, 0)]
    return [_bell(p, w, r) for (p, w, r) in seq]


@remake('dragon_bell', 'contact', 'Brass call bell on a turned wooden base, polished and a little tarnished. Click it: it '
        'rings, and an old goat-dragon rises behind the window')
def dragon_bell():
    return {'idle': [_bell()], 'ring': bell_frames()}


# ---------------------------------------------------------------- the goat-dragon
PEEK_X = WIN_BELL['cx'] - wyvern.W // 2 + 4
PEEK_Y = WIN_BELL['bottom'] + 4 - wyvern.H_WIN


def _opening():
    """The bell window's opening, in the goat sprite's coordinates."""
    from room import bell_halfwidth
    m = np.zeros((wyvern.H, wyvern.W), bool)
    for yy in range(wyvern.H):
        y = PEEK_Y + yy
        if WIN_BELL['top'] <= y < WIN_BELL['bottom']:
            hw = bell_halfwidth(y)
            if hw > 0:
                x0 = int(WIN_BELL['cx'] - hw) - PEEK_X
                x1 = int(WIN_BELL['cx'] + hw) - PEEK_X
                m[yy, max(0, x0):max(0, min(wyvern.W, x1))] = True
    return m


def _with_shadow(frames):
    """The head leaning in casts a soft shadow on the wall and sill (not on the glass)."""
    from pixel import PAL
    op = _opening()
    out = []
    for f in frames:
        c = f.copy()
        s = c.a[..., 3] > 0
        shd = np.zeros_like(s)
        shd[4:, 3:] = s[:-4, :-3]
        shd &= ~s & ~op
        c.a[shd] = (*PAL['ink'], 70)
        out.append(c)
    return out


@remake('dragon_peek', 'none', 'Old white goat-dragon behind the bell window (goat head, shaggy white mane in clumped '
        'locks, pearly teal-edged scales, fangs, spurs, frills and spines, gold hoops): rises when the bell rings, opens '
        'its amber eye, leans in over the sill, breathes out, turns to look at you, blinks, sighs and sinks back down '
        f'({len(wyvern.SCRIPT)} frames); rest: a loop of it with its head in over the sill ({len(wyvern.REST)} frames). '
        'Play it together with dragon_peek_front')
def dragon_peek():
    return {'hidden': [Canvas(wyvern.W, wyvern.H)], 'peek': wyvern.peek_frames(), 'rest': wyvern.rest_frames()}


@remake('dragon_peek_front', 'none', "The goat-dragon's head where it leans in over the sill: draw it after the room "
        'shell, with the same anims and timing as dragon_peek (empty while the goat is outside the window). Casts a '
        'soft shadow on the wall')
def dragon_peek_front():
    return {'hidden': [Canvas(wyvern.W, wyvern.H)], 'peek': _with_shadow(wyvern.peek_front_frames()),
            'rest': _with_shadow(wyvern.rest_front_frames())}
