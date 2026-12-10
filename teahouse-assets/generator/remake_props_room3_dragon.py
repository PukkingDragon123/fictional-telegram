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
    # wooden base: a turned disc, lit bevel on top, a dark lower edge, grain
    bm, bv, bu = K.vessel(BH, BW, cx, base_y - 0.5, base_y + 2.0, lambda t: 15.0 - 0.6 * t, 3.4)
    K.snap(cv, bm, bv, ['wood1', 'wood2', 'wood3', 'wood4'], [0.3, 0.55, 0.85])
    top = K.ell(BH, BW, cx, base_y - 0.5, 15.0, 3.4)
    K.put(cv, top, 'wood3'); K.put(cv, top & (xx < cx - 4), 'wood4')
    K.put(cv, top & ~K.sh(top, 0, 1) & (xx < cx + 6), 'wood5')
    for k in range(-12, 13, 5):
        cv.px(int(cx + k), int(base_y) + (1 if k % 2 else 0), 'wood2')
    # dome: a polished hemisphere
    dx = wobble
    r, dy0 = 11.6, base_y - 2.0 + press
    hws = [r * math.sqrt(max(0.0, 1 - ((dy0 - (y + 0.5)) / (r * 1.05)) ** 2)) for y in range(int(dy0 - r * 1.05), int(dy0) + 1)]
    m, v, u = K.turned(BH, BW, cx + dx, int(dy0 - r * 1.05), hws, refl=0.3)
    K.snap(cv, m, v, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], [0.28, 0.48, 0.72, 1.0])
    # the room mirrored in it: a darker band low down (the counter), a warm bounce under it
    band = m & (yy >= dy0 - 4) & (yy <= dy0 - 2)
    K.shift(cv, band & (u > -0.8), -1)
    K.put(cv, m & (yy == int(dy0)) & (u < 0.6), 'gold2')
    # window glint and a soft second highlight
    gx, gy = int(cx + dx - 5), int(dy0 - 8)
    for (ddx, ddy, c) in ((0, 0, 'white'), (1, 0, 'white'), (0, 1, 'white'), (-1, 1, 'gold4'), (2, -1, 'gold4'),
                          (1, 1, 'gold4'), (-1, 2, 'gold4')):
        cv.px(gx + ddx, gy + ddy, c)
    cv.px(int(cx + dx + 4), int(dy0 - 5), 'gold3')
    # tarnish round the foot of the dome, a small dent
    for (tx, ty) in ((-9, -1), (-8, -1), (6, -2), (7, -1), (9, -1), (-3, 0)):
        p = (int(cx + dx + tx), int(dy0 + ty))
        if m[p[1], p[0]]:
            cv.px(p[0], p[1], 'teal0' if tx % 2 else 'gold0')
    cv.px(int(cx + dx + 4), int(dy0 - 7), 'gold1'); cv.px(int(cx + dx + 5), int(dy0 - 6), 'gold3')
    K.put(cv, K.ell(BH, BW, cx + dx, dy0, r + 0.4, 1.0) & ~m & (yy >= dy0), 'gold0')   # the dome's rim
    # striker: a stem and a knob
    sy = int(dy0 - r * 1.05) - 4 + press * 2
    for y in range(sy + 2, int(dy0 - r * 1.05) + 1):
        cv.px(int(cx + dx), y, 'stone3'); cv.px(int(cx + dx) + 1, y, 'stone1')
    km = K.ell(BH, BW, cx + dx + 0.5, sy + 1.0, 2.6, 1.8)
    K.put(cv, km, 'gold2'); K.put(cv, km & (yy < sy + 1) & (xx < cx + dx + 1), 'gold4')
    K.put(cv, km & (yy > sy + 1), 'gold1')
    # sound: curved lines spreading out from the dome
    for ri in range(rings):
        rad = 15 + ri * 4
        for a in range(-48, 49, 6):
            for sgn in (-1, 1):
                x = cx + sgn * rad * math.cos(math.radians(a)) * 0.92
                y = dy0 - 7 + rad * math.sin(math.radians(a)) * 0.52
                if 1 <= x < BW - 1 and 1 <= y < BH - 1 and abs(a) < 40 - ri * 4:
                    cv.px(int(x), int(y), 'paper4' if ri < 2 else 'gold3')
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
