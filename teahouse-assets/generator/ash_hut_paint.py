"""Painters for the lumber hut's props: every one draws at the size it is asked for, shaded as a solid
from the upper left in Ashwood's ramps, then given its details by hand (labels, seals, twine, cracks,
coins, quill, shavings ...). Variety comes from each call's own parameters, so no two bottles on a
shelf are the same. Animated things return lists of frames.
"""
import math
import random

import numpy as np

from pixel import Canvas, PAL, RAMPS, step, text
import shade as SH
import ash_kit as K
import ash_props as PR
from ash_kit import hsh, stamp_canvas, clump_canvas

IRON = PR.IRON
GLASS = ['mist0', 'mist1', 'mist2', 'mist3', 'mist4', 'mist5', 'mist6']


def lathe(w, h, prof, ramp, amb=0.28, spec=0.0, spec_col=None):
    return SH.lathe_shade(w, h, prof, ramp, spec=spec, amb=amb, spec_col=spec_col)


def _ell(w, h, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


# ---------------------------------------------------------------- bottles and jars, each its own
SYRUPS = {'amber': ['spirit0', 'lamp0', 'lamp1', 'lamp2', 'lamp3', 'lamp4', 'lamp5'],
          'dark': ['char1', 'spirit0', 'lamp0', 'lamp1', 'lamp2', 'lamp3', 'lamp4'],
          'violet': ['spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4', 'lamp4', 'spirit5'],
          'pale': ['lamp1', 'lamp2', 'lamp3', 'lamp4', 'lamp5', 'lamp5', 'lamp5']}


def bottle(h, shape='tall', syrup='amber', fill=0.62, seal='cork', label='paper', cracked=False, seed=0):
    """A bottle of ash syrup. shape: tall / squat / flask / gourd; seal: cork / wax / cloth; label:
    paper / tag / none; fill: how full."""
    w = {'tall': 0.46, 'squat': 0.7, 'flask': 0.62, 'gourd': 0.6}[shape] * h
    w = max(5, int(round(w)))
    w += (w % 2 == 0)
    if shape == 'tall':
        def prof(t):
            return w * (0.16 if t < 0.12 else (0.16 + (t - 0.12) / 0.2 * 0.32 if t < 0.32 else 0.48 - max(0, t - 0.94) * 1.4))
    elif shape == 'squat':
        def prof(t):
            return w * (0.2 if t < 0.2 else (0.2 + (t - 0.2) / 0.14 * 0.28 if t < 0.34 else 0.48 - max(0, t - 0.9) * 1.6))
    elif shape == 'flask':
        def prof(t):
            return w * (0.15 if t < 0.25 else 0.48 * math.sin(math.pi * min(1.0, (t - 0.18) / 0.82)) ** 0.55 + 0.02)
    else:
        def prof(t):
            return w * (0.15 if t < 0.12 else (0.36 * math.sin(math.pi * (t - 0.12) / 0.3) if t < 0.42 else
                                              0.48 * math.sin(math.pi * min(1.0, (t - 0.3) / 0.72)) ** 0.6))
    ramp = SYRUPS[syrup]
    cv = lathe(w, h, prof, ramp, amb=0.32)
    top = int(h * (1 - fill))
    for y in range(0, top):                                     # the empty glass above the syrup
        for x in range(w):
            if cv.get(x, y)[3]:
                u = (x + 0.5 - w / 2) / max(1.0, prof(y / (h - 1)))
                cv.px(x, y, 'mist5' if u < -0.35 else ('mist4' if u < 0.45 else 'mist2'))
    for x in range(w):
        if cv.get(x, top)[3] and top > 1:
            cv.px(x, top, ramp[5] if x < w // 2 else ramp[4])
    gx = max(1, int(w * 0.27))                                  # the glint down the glass
    for y in range(max(top + 2, int(h * 0.3)), int(h * 0.84)):
        if cv.get(gx, y)[3] and (y // 2) % 3:
            cv.px(gx, y, 'mist6')
    nw = max(2, int(round(prof(0.02) * 2)))
    nx = (w - nw) // 2
    sh_ = max(1, h // 9)
    if seal == 'cork':
        for y in range(sh_):
            for x in range(nx, nx + nw):
                cv.px(x, y, 'ashsoil5' if x == nx else ('ashsoil4' if x < nx + nw - 1 else 'ashsoil2'))
    elif seal == 'wax':
        for y in range(sh_ + 2):
            for x in range(nx - 1, nx + nw + 1):
                c = 'spirit3' if x <= nx else 'spirit2'
                if y == sh_ + 1 and (x + seed) % 3 == 0:
                    c = 'spirit1'                                  # a drip of wax
                elif y == sh_ + 1:
                    continue
                cv.px(x, y, c)
    else:
        for y in range(sh_ + 1):
            for x in range(nx - 1, nx + nw + 1):
                cv.px(x, y, 'mistberry3' if x <= nx else 'mistberry2')
        cv.px(nx - 1, sh_ + 1, 'paper2'); cv.px(nx + nw, sh_ + 1, 'paper1')
    if label != 'none' and h >= 14:
        ly0 = int(h * (0.5 if shape != 'flask' else 0.55))
        lh = max(3, int(h * 0.18))
        if label == 'paper':
            for y in range(ly0, ly0 + lh):
                for x in range(1, w - 1):
                    if cv.get(x, y)[3]:
                        cv.px(x, y, 'paper3' if x < w * 0.55 else 'paper2')
            if h >= 24:
                text(cv, w // 2 - 1, ly0 + (lh - 5) // 2, 'AS'[seed % 2], 'ashsoil1')
            else:
                cv.px(w // 2, ly0 + lh // 2, 'ashsoil1')
        else:                                                       # a tag on a string round the neck
            tx, ty = w // 2 + 1, sh_ + 2
            cv.px(tx, ty, 'paper2'); cv.px(tx + 1, ty + 1, 'paper2')
            for y in range(ty + 2, ty + 2 + max(3, h // 6)):
                for x in range(tx + 1, tx + 1 + max(3, w // 3)):
                    cv.px(x, y, 'paper4' if y == ty + 2 else 'paper3')
    if cracked and h >= 16:
        x, y = int(w * 0.62), int(h * 0.35)
        for k in range(int(h * 0.3)):
            cv.px(x + (k % 3 == 1) - (k % 5 == 3), y + k, 'mist6')
    return cv


def jar_brine(h, kind='ghostgill', seed=0):
    """A wide glass jar of mushrooms in brine, a wooden lid, the mushrooms pressed against the glass."""
    w = int(h * 0.8)
    def prof(t):
        return w * (0.44 if t < 0.1 else 0.48 - max(0, t - 0.92) * 1.3)
    cv = lathe(w, h, prof, ['mist0', 'mist1', 'mist2', 'mist3', 'mist4'], amb=0.4)
    rng = random.Random(seed)
    cap = PR.MUSHROOMS[kind]['cap']
    for i in range(5):                                           # mushrooms floating in the brine
        cx = 2 + (i * 7 + seed) % max(3, w - 5)
        cy = int(h * 0.35) + (i * 5) % max(3, int(h * 0.5))
        r = max(1.5, h * 0.09)
        m = _ell(w, h, cx + 0.5, cy + 0.5, r * 1.2, r * 0.8)
        m &= cv.a[..., 3] > 0
        PR._paint(m, cap, cv, R=r, amb=0.3)
    for y in range(int(h * 0.12), int(h * 0.88)):                 # the glass catching the light
        if (y // 2) % 2:
            cv.px(int(w * 0.24), y, 'mist6')
    lid = max(2, h // 7)
    for y in range(lid):
        for x in range(1, w - 1):
            cv.px(x, y, 'ashsoil5' if y == 0 else ('ashsoil4' if x < w * 0.6 else 'ashsoil2'))
    return cv


def crock(h, glaze='ashsoil', cloth=None, seed=0):
    """A stoneware crock, its glaze running thin at the shoulder, a cloth tied over the mouth."""
    w = int(h * 0.86)
    ramp = {'ashsoil': PR.GREYCLAY, 'copper': PR.CLAY, 'ash': ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6']}[glaze]
    def prof(t):
        return w * (0.32 if t < 0.12 else 0.32 + 0.17 * math.sin(math.pi * min(1.0, (t - 0.06) / 0.94)) ** 0.7)
    cv = lathe(w, h, prof, ramp, amb=0.3, spec=0.04, spec_col=ramp[-1])
    for x in range(w):                                           # the glaze line
        y = int(h * 0.55 + 1.5 * math.sin(x * 0.9 + seed))
        if cv.get(x, y)[3]:
            cv.shift(x, y, -1)
    if cloth:
        ch = max(2, h // 5)
        for y in range(ch):
            for x in range(int(w * 0.16), int(w * 0.84)):
                cv.px(x, y, f'{cloth}3' if x < w * 0.45 else f'{cloth}2')
        for x in range(int(w * 0.14), int(w * 0.86)):
            cv.px(x, ch, 'paper3' if x % 2 else 'paper1')
    return cv


# ---------------------------------------------------------------- wood goods and tools
def spoon(h, seed=0):
    """A carved ash spoon standing on its handle end... drawn lying at a slant: bowl, neck, handle."""
    w = max(6, int(h * 0.35))
    cv = Canvas(w, h)
    bowl_h = int(h * 0.3)
    m = _ell(w, h, w / 2, bowl_h / 2 + 0.5, w * 0.45, bowl_h / 2)
    PR._paint(m, PR.ASHW_LIT[1:], cv, R=w * 0.4)
    for y in range(bowl_h // 4, bowl_h - 1):                        # the hollow of the bowl
        for x in range(int(w * 0.3), int(w * 0.7)):
            if m[y, x]:
                cv.px(x, y, 'ash3' if x < w / 2 else 'ash4')
    for y in range(bowl_h - 1, h):
        x = int(w / 2 + (y - bowl_h) * 0.0)
        cv.px(x, y, 'ash6'); cv.px(x + 1, y, 'ash4')
    cv.px(w // 2, h - 4, 'spirit2')
    return cv


def tool_board(w, h, seed=0):
    """A plank pegged to the logs, with turned pegs for tools to hang on."""
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            c = 'ash5' if y < 2 else ('ash4' if y < h - 2 else 'ash2')
            if x == 0:
                c = 'ash5'
            if x == w - 1:
                c = 'ash2'
            cv.px(x, y, c)
    K.WG.grain_pass(cv, 1, 1, w - 1, h - 1, 'h', seed=seed + 2.0, board=h - 2, contrast=0.6, ramps=('ash',))
    for px in range(8, w - 4, 26):                                # the pegs, lit on the left
        cv.px(px, h // 2, 'ash6'); cv.px(px + 1, h // 2, 'ash3'); cv.px(px, h // 2 - 1, 'ash7')
    for px in (2, w - 3):
        cv.px(px, h // 2, 'char1')                                  # the pegs that hold the board
    return cv


def axe_felling(h, seed=0):
    """A long felling axe: a straight ash haft with a swell at the end, a heavy iron head, its edge
    bright where it has been ground."""
    return PR.axe(h, seed)


def adze(h, seed=0):
    """An adze: a short curved haft, the blade across it, turned under."""
    w = max(10, int(h * 0.7))
    cv = Canvas(w, h)
    for y in range(int(h * 0.16), h):
        x = int(w * 0.25 + (y / h) * 2)
        cv.px(x, y, 'ashsoil5'); cv.px(x + 1, y, 'ashsoil3')
    bh = max(3, int(h * 0.2))
    for y in range(bh):
        for x in range(int(w * 0.25) - 1, w - 1):
            u = (x - w * 0.25) / (w * 0.75)
            c = 'ash3' if u < 0.6 else ('ash5' if u < 0.9 else 'ash7')
            if y == 0:
                c = 'ash5'
            if y == bh - 1:
                c = 'ash2'
            cv.px(x, y + int(u * u * 3), c)
    return cv


def mallet(h, seed=0):
    """A carver's mallet: a round head of burl, a short handle."""
    w = max(8, int(h * 0.62))
    cv = Canvas(w, h)
    hh = int(h * 0.42)
    m = _ell(w, h, w / 2, hh / 2, w * 0.48, hh / 2)
    PR._paint(m, ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], cv, R=w * 0.4)
    for y in range(hh, h):
        cv.px(w // 2, y, 'ashsoil5'); cv.px(w // 2 + 1, y, 'ashsoil3')
    for k in range(3):                                            # the burl's swirls
        cv.px(w // 2 - 2 + k * 2, hh // 2 + (k % 2), 'ashsoil2')
    return cv


def rope_coil(w, seed=0):
    """A coil of hemp rope hung on a peg, turns lit along their tops."""
    h = int(w * 1.0)
    cv = Canvas(w, h)
    cx, cy = w / 2, h * 0.55
    for ring in range(4):
        rx, ry = w * 0.45 - ring * 1.2, h * 0.38 - ring * 0.8
        for k in range(160):
            a = k / 160 * 2 * math.pi
            x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
            q = (k + ring * 7) % 6
            c = 'paper3' if q < 2 else ('paper2' if q < 4 else 'paper1')
            if math.sin(a) > 0.5:
                c = 'paper1' if q < 4 else 'paper0'
            cv.px(int(x), int(y), c)
    for y in range(0, int(cy - h * 0.3)):                         # the turn it hangs by
        cv.px(int(cx), y, 'paper2')
    return cv


def whetstone(w):
    h = max(4, int(w * 0.35))
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            c = 'stone3' if y == 0 else ('stone2' if y < h - 1 else 'stone1')
            if x == 0:
                c = 'stone3'
            if x == w - 1:
                c = 'stone1'
            cv.px(x, y, c)
    for x in range(w // 3, 2 * w // 3):                          # worn hollow along the top
        cv.px(x, 0, 'stone2')
    return cv


def plane_tool(w):
    """A wooden smoothing plane, its iron showing, a curl of shaving coming out of the mouth."""
    h = max(6, int(w * 0.42))
    cv = Canvas(w, h + 3)
    for y in range(3, h + 3):
        for x in range(w):
            c = 'ashsoil5' if y == 3 else ('ashsoil4' if y < h + 1 else 'ashsoil2')
            if x in (0, w - 1):
                c = 'ashsoil3'
            cv.px(x, y, c)
    ix = int(w * 0.45)
    for y in range(0, h + 1):
        cv.px(ix, y, 'ash5'); cv.px(ix + 1, y, 'ash3')
    cv.px(ix - 1, 1, 'ashsoil5'); cv.px(ix - 2, 2, 'ashsoil4')       # the wedge
    for k in range(5):                                            # a shaving curling out
        a = k * 1.1
        cv.px(int(ix + 3 + math.cos(a) * 2), int(2 + math.sin(a) * 1.5), 'ash7' if k % 2 else 'ash6')
    return cv


def carving_knife(w):
    h = max(3, w // 5)
    cv = Canvas(w, h)
    hl = int(w * 0.55)
    for x in range(hl):
        cv.px(x, h // 2, 'ashsoil5'); cv.px(x, h // 2 + 1 if h > 2 else h // 2, 'ashsoil3')
    for x in range(hl, w):
        cv.px(x, h // 2, 'ash6')
        if x < w - 2:
            cv.px(x, h // 2 + 1 if h > 2 else h // 2, 'ash3')
    return cv


def shavings(w, h, seed=0):
    """Curls of ash shaving and chips in a little drift, pale where they are fresh."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    for i in range(int(w * h / 18)):
        x = rng.uniform(2, w - 4)
        y = h - 2 - rng.random() ** 1.6 * (h - 3) * (1 - abs(x - w / 2) / (w / 2)) ** 0.5
        r = rng.uniform(1.2, 2.4)
        for k in range(8):
            a = k / 8 * 2 * math.pi * 1.3
            px, py = x + math.cos(a) * r * (1 - k / 12), y + math.sin(a) * r * 0.6
            cv.px(int(px), int(py), 'ash7' if math.sin(a) < 0 else ('ash5' if k % 2 else 'ash6'))
    return cv


def sawdust(w, h):
    """A soft heap of sawdust (flat, on the floor)."""
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h) / h
            d = u * u + v * v * 1.0
            if d <= 1:
                lit = -u * 0.6 - v * 0.8
                c = 'ashsoil6' if lit > 0.55 else ('ashsoil5' if lit > 0.1 else 'ashsoil4')
                if d > 0.82 and (x + y) % 2:
                    c = 'ashsoil4'
                cv.px(x, y, c)
    return cv


def half_bowl(w, seed=0):
    """A bowl half carved from a split round: the hollow begun, the outside still rough with bark."""
    h = int(w * 0.5)
    cv = Canvas(w, h)
    m = _ell(w, h * 2, w / 2, 0.5, w * 0.48, h)[:h]
    PR._paint(m, PR.ASHW, cv, R=w * 0.4)
    for y in range(h):
        for x in range(w):
            if m[y, x] and y > h * 0.65 and (x * 3 + y) % 7 < 2:
                cv.px(x, y, 'char2')                                 # bark left on the underside
    for y in range(0, max(2, h // 3)):                               # the flat top with the hollow begun
        for x in range(int(w * 0.08), int(w * 0.92)):
            if m[y, x] or y == 0:
                d = ((x - w / 2) / (w * 0.32)) ** 2 + ((y - 0.5) / (h * 0.28)) ** 2
                cv.px(x, y, 'ash3' if d < 1 else 'ash6')
    for k in range(4):                                             # gouge marks
        cv.px(int(w * 0.35 + k * 3), 1, 'ash2')
    return cv


def ledger(w, seed=0):
    """An open ledger lying on the counter, seen from above at a slant: two pages of rune columns,
    a ribbon, and a quill in its ink pot beside it."""
    h = int(w * 0.42)
    cv = Canvas(w + 8, h + 10)
    ox, oy = 0, 6
    for y in range(h):
        sl = (h - y) * 0.18
        for x in range(int(sl), int(w - sl * 0.4)):
            gut = abs(x - w / 2) < 1
            c = 'paper4' if x < w / 2 else 'paper3'
            if gut:
                c = 'paper1'
            if y == h - 1:
                c = 'ashsoil2'
            cv.px(ox + x, oy + y, c)
    rng = random.Random(seed)
    for page in (0, 1):                                            # columns of runes, tallies of coins
        for ln in range(2, h - 2, 2):
            x0 = int((h - ln) * 0.18) + 3 + page * (w // 2)
            x1 = x0 + rng.randint(w // 6, w // 2 - 6)
            for x in range(x0, min(x1, (page + 1) * (w // 2) - 3)):
                if rng.random() < 0.7:
                    cv.px(ox + x, oy + ln, 'ashsoil2')
    cv.line(ox + w // 2, oy + h - 1, ox + w // 2 + 2, oy + h + 3, 'spirit2')   # the ribbon
    # ink pot and quill
    ix, iy = w + 2, h + 2
    for y in range(4):
        for x in range(5):
            cv.px(ix + x - 2, iy + y, 'char2' if x > 0 else 'ash3')
    cv.px(ix, iy - 1, 'char0')
    for k in range(10):
        cv.px(ix + 1 + k // 3, iy - 1 - k, 'silroot5' if k > 3 else 'silroot3')
        if k > 4:
            cv.px(ix + 2 + k // 3, iy - 1 - k, 'silroot4')
    return cv


def parcel(w, h, seed=0):
    """A parcel wrapped in bark paper and tied with twine, a tag tucked under the knot."""
    cv = Canvas(w, h)
    top = max(2, h // 3)
    for y in range(h):
        for x in range(w):
            if y < top:
                xs = x - (top - y) * 0.6
                if xs < 0 or xs > w - (top - y) * 0.6 - 1:
                    continue
                c = 'paper3' if y > 0 else 'paper4'
            else:
                c = 'paper2' if x < w - 3 else 'paper1'
                if x == 0:
                    c = 'paper3'
            cv.px(x, y, c)
    cx = w // 2
    for y in range(h):
        if cv.get(cx, y)[3]:
            cv.px(cx, y, 'ashsoil2')
    for x in range(w):
        yy = top + (h - top) // 2
        if cv.get(x, yy)[3]:
            cv.px(x, yy, 'ashsoil2')
    cv.px(cx - 1, top - 1, 'ashsoil3'); cv.px(cx + 1, top - 1, 'ashsoil3'); cv.px(cx, top - 2, 'ashsoil2')
    cv.px(cx + 2, top + 1, 'paper4'); cv.px(cx + 3, top + 1, 'paper4'); cv.px(cx + 3, top + 2, 'paper3')
    return cv


def coins(n=5, seed=0):
    rng = random.Random(seed)
    cv = Canvas(14, 6)
    for i in range(n):
        x, y = rng.randint(0, 10), rng.randint(1, 4)
        cv.px(x, y, 'gold3'); cv.px(x + 1, y, 'gold2'); cv.px(x, y + 1, 'gold1'); cv.px(x + 1, y + 1, 'gold1')
    return cv


def service_bell(w=10):
    h = w
    def prof(t):
        return w * (0.1 if t < 0.12 else 0.18 + 0.3 * (t - 0.12) / 0.78) if t < 0.9 else w * 0.5
    cv = lathe(w, h - 1, prof, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], amb=0.3, spec=0.1, spec_col='gold4')
    out = Canvas(w, h)
    out.blit(cv, 0, 0)
    for x in range(w):
        out.px(x, h - 1, 'ashsoil2')
    return out


def service_bell_states(w=12):
    """The counter bell as the engine's states: 'idle' (one frame) and 'ring' (14 frames at 12 fps):
    the hand comes down - it dips away (anticipation), is struck and throws over (impact), rocks back
    past rest (overshoot) and settles on its foot (a damped spring, ash_phys.ring_angles). Arcs of sound
    leave it at the impact and spread and fade with the ringing's energy."""
    import ash_phys as P
    b = service_bell(w)
    W_, H_ = w + 12, w + 6
    n = 14
    th = P.ring_angles(n, 12, peak=0.2, freq=4.0)

    def frame(theta):
        cv = Canvas(W_, H_)
        s_ = math.sin(theta)
        for y in range(b.h):                                        # rock on the foot: rows above it slide
            dx = int(round((b.h - 1 - y) * s_))
            row = b.a[y]
            xs = np.nonzero(row[:, 3] > 0)[0]
            if len(xs):
                cv.a[5 + y + 1, xs + 6 + dx] = row[xs]
        return cv
    idle = [frame(0.0)]
    ring = []
    hit = int(np.argmax(np.abs(th) > 0.5 * np.abs(th).max()))       # the frame the strike lands
    for f in range(n):
        cv = frame(float(th[f]))
        age = f - hit
        energy = float(np.abs(th[f:]).max()) / (np.abs(th).max() or 1.0)
        if 0 <= age < 8 and energy > 0.08:
            sp = min(3, age // 2)                                   # the arcs spread out and fade
            c = ('paper4', 'paper3', 'paper2', 'paper1')[sp if energy > 0.35 else min(3, sp + 1)]
            y0 = 4 - sp // 2
            xl, xr = 4 - sp, 6 + w + sp
            for (x, y) in ((xl + 1, y0), (xl, y0 + 1), (xl, y0 + 2), (xl + 1, y0 + 3)):
                cv.px(x, y, c)
            for (x, y) in ((xr - 1, y0), (xr, y0 + 1), (xr, y0 + 2), (xr - 1, y0 + 3)):
                cv.px(x, y, c)
        ring.append(cv)
    return idle, ring


def candle(h, flick=1.0, f=0):
    """A tallow candle on a clay dish, its flame leaning and breathing."""
    w = max(7, int(h * 0.6))
    cv = Canvas(w, h)
    dish = 3
    for y in range(h - dish, h):
        for x in range(w):
            c = 'copper3' if y == h - dish else ('copper2' if x < w * 0.6 else 'copper1')
            cv.px(x, y, c)
    cw = max(2, w // 3)
    cx0 = (w - cw) // 2
    ct = int(h * 0.45)
    for y in range(ct, h - dish):
        for x in range(cx0, cx0 + cw):
            cv.px(x, y, 'silroot5' if x == cx0 else ('silroot4' if x < cx0 + cw - 1 else 'silroot2'))
    cv.px(cx0 + cw, ct + 2, 'silroot4'); cv.px(cx0 + cw, ct + 3, 'silroot3')      # a drip of tallow
    fx = cx0 + cw // 2
    lean = int(round(math.sin(f * 0.9) * 0.7))
    fh = max(3, int((h * 0.38) * flick))
    for k in range(fh):
        t = k / fh
        x = fx + (lean if t > 0.5 else 0)
        c = 'lamp5' if t < 0.45 else ('lamp4' if t < 0.75 else 'lamp3')
        cv.px(x, ct - 1 - k, c)
        if t < 0.4 and w > 6:
            cv.px(x - 1, ct - 1 - k, 'lamp3')
    cv.px(fx, ct - 1, 'char0')
    return cv


def paper_lantern(h, lit=1.0):
    """A lantern of ash-paper on a frame of split ash, glowing from the candle inside."""
    w = max(9, int(h * 0.7))
    w += (w % 2 == 0)
    cv = Canvas(w, h)
    cap = max(2, h // 8)
    c = (w - 1) / 2
    for y in range(h):
        t = y / (h - 1)
        if y < cap or y >= h - cap:
            for x in range(int(w * 0.18), int(w * 0.82) + 1):
                cv.px(x, y, 'ashsoil2' if x > c else 'ashsoil4')
            continue
        hw = c * (0.72 + 0.28 * math.sin(math.pi * (y - cap) / max(1, h - 2 * cap - 1)))
        for x in range(int(round(c - hw)), int(round(c + hw)) + 1):
            u = (x - c) / max(1.0, hw)
            v = abs(t - 0.5) * 2
            g = (1 - abs(u) * 0.8) * (1 - v * 0.6) * lit
            col = 'lamp5' if g > 0.66 else ('lamp4' if g > 0.42 else ('lamp3' if g > 0.24 else 'lamp2'))
            if abs(u) > 0.86:
                col = 'lamp1' if u > 0 else 'lamp2'
            cv.px(x, y, col)
    for ry in range(cap + 3, h - cap - 1, 4):                     # ribs
        for x in range(w):
            if cv.get(x, ry)[3]:
                cv.shift(x, ry, -1)
    cv.px(int(c), 0, 'ashsoil4')
    for k in range(3):                                            # a tassel of bark fibre
        cv.px(int(c), h - 1 + k if h - 1 + k < h else h - 1, 'paper2')
    return cv


def swing(frames_or_canvas, n=8, amp=1.5, phase=0.0, pivot='top', fps=12):
    """Hang a sprite and let it swing as a damped pendulum (ash_phys): the draughts in the loop push it,
    it swings and settles (no constant sine). Each frame rotates its rows round the top pivot; amp is
    the largest sideways travel at the bottom in px. The phase picks the draughts (a seed)."""
    import ash_phys as P
    base = frames_or_canvas
    L = max(12.0, base.h * 1.2)
    th = P.pendulum(n, fps, L, seed=int(phase * 1000) + base.h, strength=2.0)
    pk = float(np.abs(th).max()) or 1.0
    th = th / pk * math.asin(min(0.9, amp / max(1.0, base.h - 1)))      # a linear system: scaling stays physical
    out = []
    for t in th:
        r = P.swing_render(base, float(t), pad=3)
        cv = Canvas(base.w + 6, base.h)
        cv.a[:, :] = r.a[:base.h, :base.w + 6]
        out.append(cv)
    return out


def bark_strips(h, n=4, seed=0):
    """Strips of bark hung from a peg to dry: long, curling at their edges, each a little different."""
    rng = random.Random(seed)
    w = n * 5 + 4
    cv = Canvas(w, h)
    for i in range(n):
        x0 = 2 + i * 5 + rng.randint(-1, 1)
        ln = int(h * rng.uniform(0.7, 1.0))
        kind = ('ash', 'char', 'ash', 'ash', 'heart', 'char', 'ash')[(i + seed) % 7] if i else 'ash'
        ramp = {'ash': ['ash2', 'ash3', 'ash4', 'ash5', 'ash6'], 'char': ['char0', 'char1', 'char2', 'ash2', 'ash3'],
                'heart': ['spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4']}[kind]
        for y in range(2, ln):
            wd = 4 if y < ln - 3 else 3
            xo = x0 + int(round(math.sin(y * 0.15 + i) * 0.8))
            for k in range(wd):
                c = ramp[3] if k == 0 else (ramp[2] if k < wd - 1 else ramp[0])
                if (y + i * 3) % 7 == 0 and 0 < k < wd - 1:
                    c = ramp[1]
                cv.px(xo + k, y, c)
            if kind == 'ash' and y % 5 == 2:
                cv.px(xo + 1, y, 'ashsoil5')                         # the pale inner face where it curls
    for x in range(w):
        cv.px(x, 0, 'paper2'); cv.px(x, 1, 'paper1' if x % 2 else 'paper2')
    return cv


def garland(w, kind='ghostgill', seed=0):
    """Mushrooms threaded on a string to dry, the string sagging between two nails."""
    h = 22
    cv = Canvas(w, h)
    sag = 9
    for x in range(w):
        y = int(2 + sag * math.sin(math.pi * x / (w - 1)))
        cv.px(x, y, 'paper2')
    rng = random.Random(seed)
    xs = []
    x = 5
    while x < w - 5:
        xs.append(x)
        x += rng.randint(9, 17)
    for i in xs:
        y = int(2 + sag * math.sin(math.pi * i / (w - 1)))
        m = PR.mushroom(8, kind, seed=seed + i, n=1)
        m, _, _ = m.trim()
        cv.blit(m, i - m.w // 2, y + 1)
    return cv


def silence_bundle(h, seed=0):
    """Silence root hung to dry: a fistful of pale roots tied at the top with violet twine."""
    w = max(8, h // 2)
    cv = Canvas(w, h)
    rng = random.Random(seed)
    for k in range(6):
        x = 1 + k * (w - 3) // 6
        ln = h - rng.randint(0, h // 4)
        for y in range(4, ln):
            xx = x + int(round(math.sin(y * 0.33 + k) * 0.9 + (y / h) * (k - 2.5) * 0.6))
            cv.px(xx, y, 'silroot4' if k < 3 else 'silroot3')
            if k == 0:
                cv.px(xx - 1, y, 'silroot5')
            if y % 6 == 3 and k % 2:
                cv.px(xx + 1, y, 'silroot2')                          # a knuckle
    for x in range(1, w - 1):
        cv.px(x, 4, 'spirit3' if x % 2 else 'spirit2')
        cv.px(x, 5, 'spirit2')
    for y in range(0, 4):
        cv.px(w // 2, y, 'paper2')
    return cv


def wall_shelf(w, depth=6, seed=0):
    """A plank shelf on two carved brackets, its top seen a little, the shadow it throws on the logs."""
    h = depth + 10
    cv = Canvas(w, h)
    for y in range(depth):
        for x in range(w):
            c = 'ashsoil5' if y < depth - 3 else ('ashsoil6' if y == depth - 3 else ('ashsoil4' if y == depth - 2 else 'ashsoil2'))
            cv.px(x, y, c)
    K.WG.grain_pass(cv, 0, 0, w, depth - 3, 'h', seed=seed + 3.0, board=depth - 3, contrast=0.6, ramps=('ashsoil',))
    for bx in (4, w - 10):
        for k in range(10):
            for j in range(max(1, 6 - k // 2)):
                cv.px(bx + j, depth + k, 'ashsoil4' if j == 0 else ('ashsoil3' if j < 4 else 'ashsoil2'))
        cv.px(bx + 2, depth + 2, 'spirit2')
    return cv


def price_slate(w, h, lines=('BARK 4', 'SYRUP 9', 'WOOD 3', 'CAPS 5', 'ROOT 5'), seed=0):
    """A slate in an ash frame, the goods and their prices chalked in runes, a stub of chalk on its ledge."""
    cv = Canvas(w, h + 3)
    for y in range(h):
        for x in range(w):
            if x < 3 or y < 3 or x >= w - 3 or y >= h - 3:
                c = 'ashsoil5' if (x < 2 or y < 2) else ('ashsoil2' if (x >= w - 2 or y >= h - 2) else 'ashsoil4')
            else:
                c = 'char2' if (x * 3 + y * 5) % 13 else 'char1'
            cv.px(x, y, c)
    for i, s in enumerate(lines):
        y = 5 + i * 7
        if y + 5 < h - 3:
            text(cv, 5, y, s, 'mist5')
    for x in range(2, w - 2):
        cv.px(x, h, 'ashsoil4'); cv.px(x, h + 1, 'ashsoil2')
    cv.px(w - 9, h - 1, 'silroot5'); cv.px(w - 8, h - 1, 'silroot5'); cv.px(w - 7, h - 1, 'silroot4')
    return cv


def grow_log_frames(w, n=24, kinds=('lantern_cap', 'ghostgill', 'violet_ear'), seed=0):
    """An inoculated log lying on its bed, mushrooms coming up out of it over the loop: a bump, a
    sprout pushing up, the cap opening; each at its own time, and the first ones puffing spores."""
    rng = random.Random(seed)
    lg = PR.log_round(w, 12, 'ash', seed)
    H_ = 34
    spots = [(int(w * f), k, ph) for f, k, ph in ((0.18, kinds[0], 0.0), (0.42, kinds[1], 0.33), (0.66, kinds[0], 0.66),
                                                   (0.84, kinds[2 % len(kinds)], 0.15))]
    full = {k: PR.mushroom(16, k, seed=seed + i, n=1).trim()[0] for i, k in enumerate(set(kinds))}
    out = []
    for f in range(n):
        cv = Canvas(w, H_)
        cv.blit(lg, 0, H_ - 12)
        for (x, k, ph) in spots:
            t = (f / n + ph) % 1.0
            g = min(1.0, t / 0.7)
            spr = full[k]
            if g < 0.12:                                          # a bump in the bark
                cv.px(x, H_ - 13, 'ash6'); cv.px(x + 1, H_ - 13, 'ash5')
                continue
            hh = max(2, int(round(spr.h * g)))
            sub = spr.crop(0, spr.h - hh, spr.w, hh) if g < 0.999 else spr
            if g < 0.6:                                           # a sprout: the cap still closed, narrow
                narrow = Canvas(max(3, spr.w // 2), hh)
                for y in range(hh):
                    for xx in range(narrow.w):
                        c = sub.get(sub.w // 2 - narrow.w // 2 + xx, y)
                        if c[3]:
                            narrow.px(xx, y, c[:3])
                cv.blit(narrow, x - narrow.w // 2, H_ - 12 - hh)
            else:
                cv.blit(sub, x - sub.w // 2, H_ - 12 - hh)
            if t > 0.86 and t < 0.98:                               # a puff of spores off the ripe cap
                a = (t - 0.86) / 0.12
                for j in range(6):
                    ang = -math.pi / 2 + (j - 2.5) * 0.4
                    px = x + math.cos(ang) * (2 + a * 7)
                    py = H_ - 12 - spr.h + math.sin(ang) * (2 + a * 6)
                    cv.px(int(px), int(py), 'ash6' if a < 0.5 else 'ash5')
        out.append(cv)
    return out


def drip_barrel_frames(n=12):
    """A barrel of syrup on its side in a cradle, a wooden tap, a drop gathering and falling into a cup."""
    b = PR.barrel(30, 36, content='syrup')
    out = []
    for f in range(n):
        cv = Canvas(40, 46)
        cv.blit(b, 2, 0)
        tx, ty = 16, 26
        for k in range(5):                                        # the tap
            cv.px(tx + k, ty, 'ashsoil5'); cv.px(tx + k, ty + 1, 'ashsoil3')
        cv.px(tx + 4, ty + 2, 'ashsoil3')
        cup = PR.syrup_jar(8)
        cv.blit(cup, tx + 1, 37)
        t = f / n
        if t < 0.6:
            if t > 0.25:
                cv.px(tx + 4, ty + 3, 'lamp4')
        else:
            y = ty + 3 + int((t - 0.6) / 0.4 * 8)
            cv.px(tx + 4, y, 'lamp4'); cv.px(tx + 4, y + 1, 'lamp2')
        out.append(cv)
    return out


def steam_frames(w=16, h=26, n=24, seed=0, fps=12):
    """Steam off a kettle's spout as particles (ash_phys): each puff leaves the spout fast, is slowed by
    the air (drag), carried up by its own warmth (buoyancy) and nudged by eddies; it swells as it cools.
    The puffs are summed into one soft density and cut into two stepped-alpha levels: a plume, not
    blots. Seamless over n frames."""
    import ash_phys as P

    def spawn(r):
        return (w * 0.28 + r.uniform(-0.5, 0.5), h - 2.5, r.uniform(8, 16), r.uniform(-14, -6))
    parts = P.particles(n, fps, rate=12.0, life=2.0, spawn=spawn, accel=(3.0, -42.0), drag=2.4, turb=5.0, seed=seed)
    yy, xx = np.mgrid[0:h, 0:w]
    out = []
    for f in range(n):
        D = np.zeros((h, w))
        for (x, y, age, k) in parts[f]:
            r = 0.9 + age * 2.4
            D += (1.0 - age) ** 0.8 * np.exp(-((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2) / (r * r))
        cv = Canvas(w, h)
        for th, c, al in ((1.3, "mist6", 190), (0.55, "mist5", 110)):
            m = (D > th) & (cv.a[..., 3] == 0)
            cv.a[m, :3] = PAL[c]
            cv.a[m, 3] = al
        out.append(cv)
    return out


def rag_rug(w, h, seed=0):
    """A worn rag rug, braided in an oval of muted greys and dusky violets, lying flat on the boards."""
    cv = Canvas(w, h)
    cols = ['ashsoil3', 'mistberry1', 'ash3', 'ashsoil4', 'spirit0', 'ash4', 'ashsoil3', 'mistberry2']
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2)
            d = math.sqrt(u * u + v * v)
            if d > 1:
                continue
            ring = int(d * 9)
            c = cols[ring % len(cols)]
            braid = (x + (ring % 2) * 2) % 4 == 0
            if braid:
                c = K.name_step(c, -1)
            if d > 0.93:
                c = 'ashsoil2'
            if (x * 7 + y * 3) % 23 == 0 and d < 0.9:
                c = 'ashsoil2'                                       # worn through
            cv.px(x, y, c)
    return cv


def plank_rack(w, h, seed=0):
    """Sawn ash planks stood on end in a rack against the wall, each with its own tone and grain."""
    cv = Canvas(w, h)
    rng = random.Random(seed)
    n = max(3, w // 6)
    for i in range(n):
        x0 = 2 + i * (w - 6) // n
        lean = rng.randint(2, 5)
        th = rng.choice((4, 5, 5, 6))
        top = rng.randint(0, h // 6)
        base = rng.choice((4, 5, 5, 6))
        for y in range(top, h):
            t = (y - top) / max(1, h - top)
            x = int(x0 + lean * (1 - t))
            for k in range(th):
                c = base + (1 if k == 0 else (-2 if k == th - 1 else 0))
                cv.px(x + k, y, f'ash{max(1, min(8, c))}')
        for k in range(th):
            cv.px(x0 + lean + k, top, f'ash{min(8, base + 1)}')
    K.WG.grain_pass(cv, 0, 0, w, h, 'v', seed=seed + 4.0, board=5, contrast=0.5, ramps=('ash',))
    for y in (int(h * 0.32), int(h * 0.8)):
        for x in range(w):
            cv.px(x, y, 'ashsoil5'); cv.px(x, y + 1, 'ashsoil3'); cv.px(x, y + 2, 'ashsoil1')
    return cv


def kindling_basket(w, seed=0):
    b = PR.basket(w, int(w * 0.55))
    h = b.h + 10
    cv = Canvas(w, h)
    for i in range(7):                                         # sticks of kindling poking up
        x = 3 + i * (w - 6) // 7
        ln = 6 + (i * 5) % 7
        for k in range(ln):
            cv.px(x + k // 4, h - b.h + 2 - k, 'ash5' if k % 3 else 'ash6')
            cv.px(x + 1 + k // 4, h - b.h + 2 - k, 'ash3')
    cv.blit(b, 0, h - b.h)
    return cv


def sack_spill(w, h, kind='bark', seed=0):
    """A sack slumped open, its goods spilling over the lip and onto the floor in front of it."""
    fill = {'bark': PR.fill_bark, 'root': PR.fill_roots, 'berry': PR.fill_berries}[kind]
    s = PR.sack(w, h, ramp=['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], fill=fill)
    cv = Canvas(w + 18, h + 4)
    cv.blit(s, 0, 0)
    rng = random.Random(seed)
    for i in range(6):                                         # spilled in front
        x, y = w - 6 + rng.randint(0, 16), h - 4 + rng.randint(0, 3)
        if kind == 'berry':
            m = _ell(cv.w, cv.h, x + 0.5, y + 0.5, 1.6, 1.6)
            PR._paint(m, PR.BERRY, cv, R=1.5)
        elif kind == 'root':
            for k in range(5):
                cv.px(x + k, y + (k % 2), 'silroot4' if k < 3 else 'silroot3')
        else:
            c = PR.bark_curl(9, 4, 'ash', i)
            cv.blit(c, x - 3, y - 2)
    return cv


def ingredient_tag(word):
    w = len(word) * 4 + 5
    cv = Canvas(w, 9)
    for y in range(9):
        for x in range(w):
            cv.px(x, y, 'paper4' if y < 2 else ('paper3' if y < 7 else 'paper1'))
    text(cv, 3, 2, word, 'ashsoil1')
    return cv


def grow_rack_frames(w, h, n=24, seed=0):
    """A rack of shelves against the logs with short inoculated logs on each, mushrooms growing."""
    rows = 3
    out = []
    logs = []
    for r in range(rows):
        logs.append(grow_log_frames(w - 8, n, kinds=(('lantern_cap', 'ghostgill', 'violet_ear'), ('ghostgill', 'ashpuff', 'violet_ear'),
                                                   ('ashpuff', 'lantern_cap', 'ghostgill'))[r], seed=seed + r * 7))
    for f in range(n):
        cv = Canvas(w, h)
        for x in (1, w - 4):
            for y in range(h):
                cv.px(x, y, 'ashsoil4'); cv.px(x + 1, y, 'ashsoil3'); cv.px(x + 2, y, 'ashsoil1')
        for r in range(rows):
            sy = int((r + 1) * h / rows) - 3
            for x in range(1, w - 1):
                cv.px(x, sy, 'ashsoil5'); cv.px(x, sy + 1, 'ashsoil3'); cv.px(x, sy + 2, 'ashsoil1')
            lf = logs[r][(f + r * 5) % n]
            cv.blit(lf, 4, sy - lf.h)
        out.append(cv)
    return out


def crosscut_saw(w):
    """A long crosscut saw: a narrow blade with a curved back, raker teeth along its edge catching the
    light, a wooden handle stood up at each end."""
    h = 14
    cv = Canvas(w, h)
    for x in range(6, w - 6):
        t = (x - 6) / max(1, w - 13)
        top = 4 + int(round(3 * (1 - math.sin(math.pi * t))))
        bot = 10
        for y in range(top, bot):
            c = 'ash6' if y == top else ('ash5' if y < top + 2 else ('ash4' if y < bot - 1 else 'ash3'))
            cv.px(x, y, c)
        tooth = x % 4
        if tooth == 0:
            cv.px(x, bot, 'ash5'); cv.px(x, bot + 1, 'ash3')
        elif tooth == 1:
            cv.px(x, bot, 'ash3')
    for x0 in (0, w - 6):
        for y in range(0, h - 1):
            cv.px(x0 + 2, y, 'ashsoil5'); cv.px(x0 + 3, y, 'ashsoil3')
        cv.px(x0 + 1, 0, 'ashsoil4'); cv.px(x0 + 4, 0, 'ashsoil2')
    return cv


def chisel_rack(w, seed=0):
    """A little rack of chisels and gouges, their handles worn, their steel catching the light."""
    h = 26
    cv = Canvas(w, h)
    for x in range(w):
        cv.px(x, 6, 'ashsoil5'); cv.px(x, 7, 'ashsoil4'); cv.px(x, 8, 'ashsoil2')
    for i, x in enumerate(range(3, w - 3, 5)):
        hl = 8 + (i * 3) % 4
        for y in range(0, hl):
            cv.px(x, y, 'ashsoil5' if i % 2 else 'ashsoil4'); cv.px(x + 1, y, 'ashsoil3')
        bl = 9 + (i * 5) % 6
        for y in range(9, 9 + bl):
            cv.px(x, y, 'ash6'); cv.px(x + 1, y, 'ash3')
        if i % 3 == 1:
            cv.px(x - 1, 9 + bl - 1, 'ash5')                        # a gouge's curve
    return cv


def mug(h):
    w = int(h * 0.9)
    def prof(t):
        return w * 0.36
    cv = lathe(w, h, prof, PR.GREYCLAY, amb=0.3)
    out = Canvas(w + 3, h)
    out.blit(cv, 0, 0)
    for y in range(2, h - 2):
        out.px(w + 1 if 2 < y < h - 3 else w, y, 'ashsoil3')
    out.px(w, 2, 'ashsoil3'); out.px(w, h - 3, 'ashsoil3')
    for x in range(1, w - 1):
        out.px(x, 1, 'lamp1' if x < w - 2 else 'ashsoil2')         # tea, dark amber
    return out


def spoon_pile(w, seed=0):
    rng = random.Random(seed)
    cv = Canvas(w, 10)
    for i in range(4):
        s = spoon(18, seed + i)
        s.a = np.rot90(s.a, 1 if i % 2 else 3).copy()
        c = Canvas(s.a.shape[1], s.a.shape[0]); c.a = s.a
        cv.blit(c, (i * 5) % max(1, w - 18), 1 + i % 3)
    return cv


def hanging_basket(w, fill=None, seed=0):
    b = PR.basket(w, int(w * 0.6), fill=fill)
    cv = Canvas(w, b.h + 10)
    cv.line(w // 2, 0, 2, 10, 'paper1'); cv.line(w // 2, 0, w - 3, 10, 'paper1')
    cv.blit(b, 0, 10)
    return cv


def drying_tray(w, kind='ghostgill', seed=0):
    """A frame of split ash with a mesh of twine, mushrooms laid out on it to dry, hung on a nail."""
    h = int(w * 0.42)
    cv = Canvas(w, h)
    for y in range(4, h):
        for x in range(w):
            frame = x < 2 or x >= w - 2 or y < 6 or y >= h - 2
            if frame:
                c = 'ashsoil5' if (x < 1 or y < 5) else 'ashsoil3'
            else:
                c = 'paper1' if (x + y) % 3 == 0 else ('ashsoil1' if (x - y) % 3 else 'paper0')
            cv.px(x, y, c)
    cv.line(w // 2, 0, 3, 4, 'paper2'); cv.line(w // 2, 0, w - 4, 4, 'paper2')
    rng = random.Random(seed)
    for i in range(int(w / 7)):
        m = PR.mushroom(8, kind, seed=seed + i, n=1).trim()[0]
        cv.blit(m, 3 + i * 7 + rng.randint(-1, 1), 6 + rng.randint(0, h - 16))
    return cv


def crate_stack(w, h, seed=0):
    """Two crates stacked, the top one open with bark curls in it, a sack slumped against them."""
    cv = Canvas(w, h)
    c1 = PR.crate(w - 6, int(h * 0.5), fill=None)
    c2 = PR.crate(w - 10, int(h * 0.45), fill=PR.fill_bark)
    cv.blit(c1, 0, h - c1.h)
    cv.blit(c2, 4, h - c1.h - c2.h + 3)
    return cv


def mushroom_log_frames(h, r=11.0, lean=-4, kinds=('lantern_cap', 'ashpuff'), seed=0, n=24, side=18):
    """An inoculated ash log stood on end and leaned on the wall: its bark fissured, wax-sealed plug
    holes in rows, the sawn top end; mushrooms bursting out of it in dense clusters - caps from the
    front, brackets off the sides, puffballs in the crotches. Spores drift off the ripe ones and the
    lantern caps' spots pulse (n frames)."""
    rng = random.Random(seed)
    W_ = int(2 * r + 2 * side + abs(lean)) + 2
    H_ = h + 18
    bx = side + r + max(0, -lean) + 1                                # the foot's centre
    ox0, oy0 = K.ORIGIN[0], K.ORIGIN[1]
    K.set_origin(0, H_ - 1)
    sc = K.Scene(W_, H_)
    K.tube(sc, (bx, 0.0, 0.0), (bx + lean, float(h), 0.0), r, r * 0.9, 1,
           K.fibre_bark(seed * 3.1 + 2.0, lift=-3, lam=6.0), cap=False)
    K.set_origin(ox0, oy0)
    log = K.to_canvas(sc) if hasattr(K, 'to_canvas') else sc.canvas()

    def axis(t):
        return bx + lean * t, H_ - 1 - h * t
    # the sawn top: an end-grain ellipse
    tx, ty = axis(1.0)
    PR.end_grain(log, tx, ty, r * 0.92, r * 0.42, 'ash', crack=True)
    # wax-sealed plugs in a diamond pattern
    for i in range(int(h / 14)):
        t = 0.08 + i * 14 / h
        cx, cy = axis(t)
        for s in ((-0.45, 0.55) if i % 2 else (0.0,)):
            x = int(round(cx + s * r))
            log.px(x, int(cy), 'paper2'); log.px(x + 1, int(cy), 'paper1')
            log.px(x, int(cy) - 1, 'paper3')
    # moss in the bark's cracks low down and on the shaded side
    for j in range(5):
        t = 0.04 + j * 0.13
        cx, cy = axis(t)
        nm = ('moss_b', 'moss_a', 'moss_b', 'moss_a', 'moss_b')[j]
        st = K.stamp_canvas(nm, 'ashleaf', 0)
        log.blit(st, int(cx + (r * 0.1 if j % 2 else -r * 0.7)), int(cy) - st.h)
    cv = Canvas(W_, H_)
    cv.blit(log, 0, 0)
    # the mushrooms: (t up the log, where: 'L' / 'R' side or 'F' front, kind, size); each spot a main
    # flush and a smaller one beside it
    k0, k1 = kinds[0], kinds[1 % len(kinds)]
    plan = [(0.07, 'F', k1, 13), (0.14, 'R', k0, 17), (0.22, 'L', k0, 18), (0.31, 'F', k0, 16),
            (0.39, 'R', k1, 14), (0.46, 'L', k1, 14), (0.55, 'F', k0, 17), (0.63, 'R', k0, 18),
            (0.71, 'L', k0, 16), (0.79, 'F', k1, 13), (0.86, 'R', k1, 14), (0.92, 'L', k0, 15), (0.98, 'F', k0, 15)]
    plan += [(t + 0.035, w_, k, max(9, sz - 5)) for (t, w_, k, sz) in plan[1::2]]
    spores = []
    for j, (t, where, kind, sz) in enumerate(plan):
        sz = int(sz + rng.randint(-1, 1))
        spr = PR.mushroom(sz, kind, seed=seed * 31 + j, n=None if kind != 'violet_ear' else 2 + j % 2)
        spr, _, _ = spr.trim()
        if where != 'F' and kind not in ('violet_ear', 'ashpuff'):
            spr = _lean_out(spr, where)
        o = K.outlined(spr)
        cx, cy = axis(t)
        if where == 'L':
            x = int(round(cx - r - o.w + 5))
        elif where == 'R':
            x = int(round(cx + r - 5))
        else:
            x = int(round(cx - o.w / 2 + rng.randint(-3, 3)))
        y = int(round(cy - o.h + 3))
        cv.blit(o, x, y)
        if kind in ('ghostgill', 'lantern_cap', 'violet_ear'):
            spores.append((x + o.w // 2, y + 1, j, kind))
    import ash_phys as P
    sp_rng = random.Random(seed * 7 + 3)

    def spawn(r):                                                   # a ripe cap lets go: a puff up and out
        sx, sy, j, kind = spores[r.randrange(len(spores))] if spores else (0, 0, 0, 'ghostgill')
        return (sx + r.uniform(-1.5, 1.5), sy, r.uniform(-14, 14), r.uniform(-30, -14))
    spore_parts = P.particles(n, 6, rate=2.2, life=2.2, spawn=spawn, accel=(0.0, 9.0), drag=2.2, turb=6.0,
                              seed=seed) if spores else [[] for _ in range(n)]
    glow = P.spring_noise(n, 6, freq=0.7, zeta=0.4, kicks=4, seed=seed + 11)
    frames = []
    for f in range(n):
        fr = cv.copy()
        pulse = glow[f] > -0.25
        if not pulse:                                                # the lantern caps' spots dim and come up
            m = np.all(fr.a[..., :3] == PAL['lamp5'], -1) & (fr.a[..., 3] > 0)
            fr.a[m, :3] = PAL['lamp4']
        for (x, y, age, kslot) in spore_parts[f]:                     # spores: ejected, then gravity and drag
            kind = spores[kslot % len(spores)][3]
            c = {'lantern_cap': 'lamp4', 'violet_ear': 'spirit4'}.get(kind, 'mist5')
            if age > 0.6:
                c = {'lantern_cap': 'lamp2', 'violet_ear': 'spirit2'}.get(kind, 'ash5')
            fr.px(int(x), int(y), c)
        frames.append(fr)
    return frames


def _lean_out(spr, where):
    """A cap growing from the side of an upright log bends out and up: shear its stem rows outward."""
    out = Canvas(spr.w + 3, spr.h)
    for y in range(spr.h):
        t = y / max(1, spr.h - 1)                                    # 0 at the cap, 1 at the foot
        dx = int(round(3 * t)) if where == 'L' else -int(round(3 * t))
        for x in range(spr.w):
            c = spr.get(x, y)
            if c[3]:
                out.px(x + dx + (0 if where == 'L' else 3), y, c[:3])
    return out


def loft(w, seed=0):
    """A storage loft under the roof: a log beam carrying a deck of planks, braced to the wall; on it
    the overflow - sacks, a crate, a basket, a coil of rope, a bundle of bark - their feet hidden by
    the beam, a sack's corner and a rope's end hanging over it."""
    rng = random.Random(seed)
    H_ = 48
    beam_y = 24
    cv = Canvas(w, H_)
    # what stands on it (drawn first; the beam hides their feet)
    x = 4
    things = [PR.sack(22, 22, seed=1, ramp=['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], fill=PR.fill_roots),
              PR.crate(26, 18, seed=2, fill=PR.fill_bark), PR.basket(20, 13, seed=3, fill=PR.fill_mushrooms('ashpuff')),
              rope_coil(18, 4), PR.sack(20, 21, seed=5, ramp=['ash2', 'ash3', 'ash4', 'ash5', 'ash6']),
              PR.bark_bundle(24, 12, 'char', seed=6), PR.sack(22, 20, seed=7, fill=PR.fill_berries),
              PR.crate(22, 16, seed=8)]
    for t in things:
        o = K.outlined(t)
        if x + o.w > w - 2:
            break
        cv.blit(o, x, beam_y + 3 - o.h)
        x += o.w - 2 + rng.randint(0, 3)
    # the beam: a squared log, lit on top, its underside in shade
    for xx in range(w):
        for k, c in enumerate(('ash6', 'ash5', 'ash5', 'ash4', 'ash4', 'ash3', 'ash2', 'char2')):
            cv.px(xx, beam_y + k, c)
    K.WG.grain_pass(cv, 0, beam_y + 1, w, beam_y + 6, 'h', seed=seed + 5.0, board=5, contrast=0.5, ramps=('ash',))
    for xx in range(w):
        cv.px(xx, beam_y + 8, 'char1')                               # the deck's edge in shadow under it
    # the braces down to the wall, rope-lashed
    for bx0 in (6, w - 14):
        for k in range(14):
            for j in range(3):
                cv.px(bx0 + k // 2 + j, beam_y + 8 + k, ('ash5', 'ash4', 'ash2')[j])
        cv.px(bx0 + 1, beam_y + 8, 'paper2'); cv.px(bx0 + 2, beam_y + 9, 'paper1')
    # a sack's corner and a rope end hanging over
    for k in range(7):
        cv.px(w // 3 + (k % 2), beam_y + 8 + k, 'paper2' if k % 3 else 'paper1')
    for yy in range(beam_y + 1, beam_y + 5):
        for xx in range(w - 40, w - 33):
            cv.px(xx, yy, 'ashsoil4' if yy == beam_y + 1 else 'ashsoil3')
    return cv


def ladder(h, w=20, lean=8, seed=0):
    """A ladder of two ash poles with pegged rungs, leaned up to the loft; the left pole in the light."""
    cv = Canvas(w + lean + 2, h)
    rails = []
    for (x0, lit) in ((1, True), (w - 3, False)):
        pts = []
        for y in range(h):
            t = 1 - y / (h - 1)
            x = int(round(x0 + lean * t))
            cols = ('ash7', 'ash5', 'ash3') if lit else ('ash5', 'ash4', 'ash2')
            for k, c in enumerate(cols):
                cv.px(x + k, y, c)
            if hsh(y // 5, x0, seed) < 0.12:
                cv.px(x + 1, y, 'ash3')
            pts.append(x)
        rails.append(pts)
    for y in range(6, h - 2, 12):
        a, b = rails[0][y] + 3, rails[1][y]
        for x in range(a, b):
            cv.px(x, y, 'ash6'); cv.px(x, y + 1, 'ash4'); cv.px(x, y + 2, 'char2')
        cv.px(rails[0][y] + 1, y + 1, 'paper2'); cv.px(rails[1][y] + 1, y + 1, 'paper1')   # the pegs
    return cv


def mistberry_bundle(h, seed=0):
    """Mistberry sprigs hung head-down to dry, tied at the top in violet twine: the stalks spread,
    a cluster of dusky berries at each end, a few ashen leaves."""
    rng = random.Random(seed)
    w = max(14, int(h * 0.62))
    cv = Canvas(w, h)
    tie = (w // 2, 5)
    ends = []
    for k in range(4):
        ex = 2 + k * (w - 6) // 3 + rng.randint(-1, 1)
        ey = h - 9 - rng.randint(0, h // 4)
        ends.append((ex, ey))
        PR.K_line(cv, tie[0], tie[1], ex, ey, 'ash3' if k % 2 else 'ashleaf2')
    for k, (ex, ey) in enumerate(ends):
        cl = PR.mistberry_cluster(10, 10, seed=seed * 5 + k, n=4)
        cl, _, _ = cl.trim()
        cl.a = cl.a[::-1].copy()                                     # head-down
        cv.blit(cl, ex - cl.w // 2, ey - 1)
    for y in range(0, 5):
        cv.px(tie[0], y, 'paper2')
    for x in range(tie[0] - 2, tie[0] + 3):
        cv.px(x, 5, 'spirit3' if x % 2 else 'spirit2'); cv.px(x, 6, 'spirit2')
    return cv


def bench_plane(w=40):
    """A wooden smoothing plane seen from the side: the body with its grain, the tote at the back, the
    front knob, the iron and its wedge set at a slant, a shaving curling out of the mouth."""
    h = 22
    cv = Canvas(w, h)
    top, bot = 10, h - 2
    for x in range(w):
        y0 = top + (2 if x < 2 or x > w - 3 else 0)
        for y in range(y0, bot + 1):
            if y == bot:
                c = 'char1'
            elif y == y0:
                c = 'ashsoil6' if x < w * 0.6 else 'ashsoil5'
            elif y == y0 + 1:
                c = 'ashsoil5'
            else:
                c = 'ashsoil4' if (y + x // 9) % 4 else 'ashsoil3'
            if x == 0 or x == w - 1:
                c = 'ashsoil2'
            cv.px(x, y, c)
    for x in range(3, 13):                                          # the tote, an open loop
        for y in range(2, top):
            edge = y == 2 or x in (3, 4, 11, 12)
            if edge:
                cv.px(x, y, 'ashsoil5' if (y == 2 or x == 3) else 'ashsoil3')
    for (x, y) in ((4, 3), (5, 2)):
        cv.px(x, y, 'ashsoil6')
    for x in range(w - 10, w - 4):                                  # the front knob
        for y in range(5, top):
            d = ((x - (w - 7)) / 3.2) ** 2 + ((y - 7.5) / 2.6) ** 2
            if d <= 1.0:
                cv.px(x, y, 'ashsoil6' if (x < w - 7 and y < 7) else ('ashsoil4' if d < 0.6 else 'ashsoil3'))
    mx = int(w * 0.5)
    for k in range(0, bot - 4):                                     # the iron, slanted back, and the wedge
        x = mx - 4 + k // 2
        y = 4 + k
        cv.px(x, y, 'ash6'); cv.px(x + 1, y, 'ash4')
        if y < top + 3:
            cv.px(x - 1, y, 'ashsoil5'); cv.px(x - 2, y, 'ashsoil4')
    for (dx, dy, c) in ((4, top - 1, 'paper4'), (5, top - 2, 'paper4'), (6, top - 3, 'paper3'), (7, top - 3, 'paper3'),
                        (8, top - 2, 'paper2'), (7, top - 1, 'paper2'), (6, top - 1, 'paper3')):
        cv.px(mx + dx, dy, c)                                       # a shaving curling out of the mouth
    return cv


def felling_axe_lying(w=72):
    """The felling axe laid on the bench: the haft from its swelled knob up to the head, the head
    standing with its bit resting on the boards, the edge honed pale."""
    h = 24
    cv = Canvas(w, h)
    hx = w - 15
    for x in range(0, hx + 2):                                      # the haft, a slight S
        t = x / hx
        yc = 19 - 10 * t + 1.2 * math.sin(t * math.pi * 2)
        th = 3 if x > 4 else 4
        for k in range(th):
            y = int(round(yc)) + k - 1
            c = ('ashsoil6', 'ashsoil5', 'ashsoil3', 'ashsoil2')[k]
            if 0.35 < t < 0.55 and k == 1:
                c = 'ashsoil4'                                      # worn pale where the hands go - darker with grime
            cv.px(x, y, c)
    for y in range(17, 23):                                         # the knob
        cv.px(0, y, 'ashsoil4'); cv.px(1, y, 'ashsoil3')
    for y in range(0, h):                                           # the head: poll on top, bit flaring down
        if y < 5:
            x0, x1 = hx + 2, hx + 9
        elif y < 11:
            x0, x1 = hx + 1, hx + 10
        else:
            f = (y - 11) / (h - 12)
            x0, x1 = int(hx + 2 - 3 * f), int(hx + 9 + 4 * f)
        for x in range(x0, x1 + 1):
            c = 'ash4'
            if x == x0 or y == 0:
                c = 'ash5'
            if x == x1:
                c = 'ash2'
            if y >= h - 3:
                c = 'ash7' if y == h - 1 else 'ash6'              # the honed edge
            elif y > 13 and x < x0 + 3:
                c = 'ash5'
            cv.px(x, y, c)
    for y in (7, 8, 9):                                             # the eye, the haft wedged through it
        cv.px(hx + 4, y, 'ashsoil3'); cv.px(hx + 5, y, 'ashsoil4')
    cv.px(hx + 4, 3, 'ash6'); cv.px(hx + 5, 2, 'ash6')
    return cv


def carved_bowl_half(w=62, seed=1):
    """The bowl on the bench, half done: pale carved ash with the light on its upper left, the hollow
    gouged dark inside with its back wall catching the lantern, facets of the knife on the outside,
    a patch of bark still on the unfinished underside."""
    h = int(w * 0.5)
    cv = Canvas(w, h)
    cx, rimy, rx, ry = w / 2, 8.5, w / 2 - 1, 7.5
    for y in range(h):
        for x in range(w):
            X, Y = x + 0.5, y + 0.5
            rim = ((X - cx) / rx) ** 2 + ((Y - rimy) / ry) ** 2 <= 1.0
            t = (Y - rimy) / (h - rimy)
            hw = rx * math.sqrt(max(0.0, 1 - t * t)) if Y >= rimy else -1
            body = Y >= rimy and abs(X - cx) <= max(hw, 4)
            if not (rim or body):
                continue
            n = (X - cx) / rx
            if rim:
                inner = ((X - cx) / (rx - 3)) ** 2 + ((Y - rimy) / (ry - 1.8)) ** 2 <= 1.0
                if inner:
                    if Y < rimy - 0.5:
                        c = 'ashsoil3' if K.hsh((x + y) // 3, y // 2, seed + 5) < 0.3 else 'ashsoil4'   # back wall, gouge facets
                        if n < -0.3 and Y < rimy - 3.5:
                            c = 'ashsoil5'
                        if n > 0.5:
                            c = 'ashsoil3'
                    else:
                        c = 'ashsoil2' if Y < rimy + ry - 3.5 else 'ashsoil1'      # deep in the hollow
                    cv.px(x, y, c)
                    continue
                cv.px(x, y, 'ashsoil6' if (Y < rimy and n < 0.6) else 'ashsoil5')   # the rim
                continue
            c = 'ashsoil5' if n < -0.45 else ('ashsoil4' if n < 0.15 else ('ashsoil3' if n < 0.62 else 'ashsoil2'))
            if K.hsh((x + (y // 3) * 2) // 4, y // 3, seed) < 0.28 and c != 'ashsoil2':
                c = {'ashsoil5': 'ashsoil4', 'ashsoil4': 'ashsoil3', 'ashsoil3': 'ashsoil2'}[c]   # knife facets
            if n > 0.25 and Y > h - 9 and (K.hsh(x // 2, y, seed) < 0.75):
                c = 'char2' if K.hsh(x, y, seed + 1) < 0.5 else 'ash2'                       # bark still on
            if y == h - 1:
                c = 'ashsoil2'
            cv.px(x, y, c)
    return cv


def bench_shavings(w=26, seed=3):
    """A few curls of pale shaving on the bench beside the bowl, and one long ribbon."""
    rng = random.Random(seed)
    cv = Canvas(w, 8)
    curl = [(1, 0, 'paper4'), (2, 0, 'ashsoil6'), (3, 1, 'ashsoil6'), (0, 1, 'ashsoil6'), (0, 2, 'ashsoil5'),
            (3, 2, 'ashsoil4'), (1, 3, 'ashsoil4'), (2, 3, 'ashsoil3')]
    x = 0
    while x < w - 10:
        yo = rng.randint(2, 4)
        for (dx, dy, c) in curl:
            cv.px(x + dx, yo + dy, c)
        x += 5 + rng.randint(0, 2)
    for k in range(9):                                              # a ribbon trailing off
        cv.px(x + k, 6 - (k % 4 == 1), 'ashsoil5' if k % 3 else 'paper4')
        cv.px(x + k, 7, 'ashsoil3')
    return cv


def crosscut_saw_solid(w=232):
    """The long crosscut saw, solid: a dark iron blade with a curved back and its top edge lit, the
    raker teeth along the bottom, an upright wooden handle at each end with a grip hole."""
    h = 22
    cv = Canvas(w, h)
    for x in range(7, w - 7):
        t = (x - 7) / max(1, w - 15)
        top = 5 + int(round(3 * (1 - math.sin(math.pi * t))))
        bot = 15
        for y in range(top, bot):
            if y == top:
                c = 'ash6'
            elif y == top + 1:
                c = 'ash4'
            elif y < bot - 2:
                c = 'ash2' if (x // 23) % 2 else 'ash3'
            else:
                c = 'ash1'
            cv.px(x, y, c)
        k = x % 5                                                   # the teeth
        if k in (0, 1, 3):
            cv.px(x, bot, 'ash3' if k == 0 else 'ash1')
        if k == 0:
            cv.px(x, bot + 1, 'ash4')
    for x in range(14, w - 14, 37):                                 # rivet-bright file marks along the back
        cv.px(x, 8 + int(round(3 * (1 - math.sin(math.pi * (x - 7) / (w - 15))))) - 1, 'ash5')
    for x0 in (0, w - 8):
        for y in range(0, h - 1):
            for dx in range(8):
                hole = 4 <= y <= 11 and 2 <= dx <= 5
                if hole:
                    continue
                c = 'ashsoil5' if dx < 2 else ('ashsoil4' if dx < 6 else 'ashsoil2')
                if y == 0:
                    c = 'ashsoil6'
                cv.px(x0 + dx, y, c)
        for y in (4, 11):
            for dx in range(2, 6):
                cv.px(x0 + dx, y, 'ashsoil2' if y == 4 else 'ashsoil5')
    return cv


def soft_shadow(spr, dx=2, dy=3, alpha=70):
    """The sprite's silhouette as a see-through char shadow, offset down and right (no outline)."""
    out = Canvas(spr.w + dx + 2, spr.h + dy + 2)
    m = spr.a[..., 3] > 0
    ys, xs = np.nonzero(m)
    out.a[ys + dy + 1, xs + dx + 1, :3] = PAL['char0']
    out.a[ys + dy + 1, xs + dx + 1, 3] = alpha
    return out
