"""The lumber hut's craft props: old, worn, hand-made things of a woodcutter's life, each painted large
enough to show how it is made - grain, rust, lashings, stitching, wear. No glass, no pottery.

Light from the upper left; every piece is shaded in at least three values of its own ramp; selout is
added when the prop is placed (ash_hut_props.add). Ramps (all registered by ash_palette): wood is
ashsoil (warm grey-brown, smoke-darkened ash), iron is ash/char with rust in lamp0/copper1, rope and
rawhide paper, leather ashsoil with copper, wool mistberry/spirit, fur ashsoil/ash with paper tips.
"""
import math
import random

import numpy as np

from pixel import Canvas, PAL
import ash_palette                                                   # noqa: F401  (registers the ramps)
import ash_kit as K

WOOD = ['wood1', 'wood2', 'wood3', 'wood4', 'wood5', 'wood6']
GREYWOOD = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'ashsoil6']
DWOOD = ['char1', 'ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4']
IRON = ['char0', 'char1', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5']
STEEL = ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6', 'ash7']
ROPE = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
LEATHER = ['char1', 'copper0', 'copper1', 'ashsoil3', 'copper2', 'ashsoil4']
WOOL = ['mistberry0', 'mistberry1', 'mistberry2', 'mistberry3', 'mistberry4']
FELT = ['char0', 'char1', 'char2', 'ash2', 'ash3']
BIRCH = ['ash3', 'ash5', 'ash6', 'ash7', 'ash8']
STONE = ['stone0', 'stone1', 'stone2', 'stone3', 'stone4']


def _pick(ramp, t):
    """t in 0..1 -> a colour of the ramp."""
    return ramp[max(0, min(len(ramp) - 1, int(round(t * (len(ramp) - 1)))))]


def rod(cv, x0, y0, x1, y1, r, ramp, cap=True, grain=0, seed=0):
    """A round rod (a haft, a pole, a shaft) from (x0, y0) to (x1, y1), radius r: lit along its upper-left
    side, the far side dark, a one-pixel rim of the darkest tone where it turns away. grain > 0 adds
    darker streaks along its length every `grain` px (staggered)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    if nx + ny > 0:                                                  # the normal facing the light (upper left)
        nx, ny = -nx, -ny
    for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            px, py = x + 0.5 - x0, y + 0.5 - y0
            t = px * ux + py * uy
            if not cap and (t < 0 or t > L):
                continue
            tc = min(max(t, 0), L)
            ox, oy = px - tc * ux, py - tc * uy
            d = math.hypot(ox, oy)
            if d > r:
                continue
            s = (ox * nx + oy * ny) / max(0.5, r)                     # +1 toward the light
            b = 0.5 + 0.5 * s
            if s < -0.7:
                b = 0.0
            c = _pick(ramp, 0.12 + 0.88 * b)
            if grain and 0 < t < L and abs(s) < 0.75:
                q = (s + 1) * 2.2 + 0.35 * math.sin(t * 0.13 + seed)
                if (q % 1.0) < 0.28 and K.hsh(int(q), int(t) // grain, seed) < 0.6:
                    c = _pick(ramp, max(0.0, 0.12 + 0.88 * b - 0.28))    # a grain streak running the length
            cv.px(x, y, c)


def slab(cv, x0, y0, w, h, ramp, grain=True, seed=0, edge=True):
    """A flat board face: lit top edge, dark bottom edge, wavy grain lines and the odd knot."""
    rng = random.Random(seed)
    lines = [rng.uniform(1, max(1, h - 2)) for _ in range(max(1, h // 3))]
    knots = [(rng.uniform(3, max(4, w - 3)), rng.uniform(1, max(2, h - 2))) for _ in range(max(0, w // 40))]
    for y in range(h):
        for x in range(w):
            c = ramp[len(ramp) // 2]
            if grain:
                for ly in lines:
                    if abs(y - (ly + 0.8 * math.sin(x * 0.11 + ly))) < 0.5:
                        c = ramp[max(0, len(ramp) // 2 - 1)]
                for (kx, ky) in knots:
                    d = math.hypot((x - kx) / 2.2, y - ky)
                    if d < 1.0:
                        c = ramp[max(0, len(ramp) // 2 - 2)]
                    elif d < 1.8 and y < ky:
                        c = ramp[min(len(ramp) - 1, len(ramp) // 2 + 1)]
            if edge and y == 0:
                c = ramp[-1]
            elif edge and y == 1 and h > 4:
                c = ramp[-2]
            elif edge and y == h - 1:
                c = ramp[0]
            if edge and x == 0 and y > 0:
                c = ramp[min(len(ramp) - 1, len(ramp) // 2 + 1)]
            elif edge and x == w - 1:
                c = ramp[1]
            cv.px(x0 + x, y0 + y, c)


def rust(cv, x0, y0, w, h, n, seed=0, on=None):
    """A few clusters of rust (two or three pixels each, never single specks) on painted pixels."""
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.randint(x0, x0 + max(0, w - 2)), rng.randint(y0, y0 + max(0, h - 2))
        for (dx, dy, c) in ((0, 0, 'copper1'), (1, 0, 'lamp0'), (0, 1, 'copper0'))[:rng.randint(2, 3)]:
            if cv.get(x + dx, y + dy)[3] and (on is None or on(x + dx, y + dy)):
                cv.px(x + dx, y + dy, c)


def stitches(cv, pts, c='paper3', every=2):
    for i, (x, y) in enumerate(pts):
        if i % every == 0:
            cv.px(x, y, c)


def ellipse_mask(w, h, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def paint_round(cv, mask, ramp, ox=0, oy=0, rim=True):
    """Shade a mask as a rounded form lit from the upper left (distance-to-edge and the light side)."""
    from scipy import ndimage
    d = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return
    cx, cy = xs.mean(), ys.mean()
    R = max(1.0, d.max())
    for y, x in zip(ys, xs):
        u, v = (x - cx) / max(1.0, (xs.max() - xs.min()) / 2), (y - cy) / max(1.0, (ys.max() - ys.min()) / 2)
        lam = 0.55 - 0.45 * u - 0.5 * v
        b = lam * (0.6 + 0.4 * min(1.0, d[y, x] / R * 2))
        if rim and d[y, x] <= 1.0 and (u + v) > 0.2:
            b = 0.0
        cv.px(ox + x, oy + y, _pick(ramp, max(0.0, min(1.0, b))))


# ---------------------------------------------------------------- tools
def froe(h=48):
    """A froe for riving shingles: a long blade standing out at right angles from its haft, the eye a
    wrapped loop of iron at the blade's end, the haft of ash worn pale near the top."""
    w = 40
    cv = Canvas(w, h)
    for x in range(4, w - 1):                                       # the blade, its back lit, its edge thin
        for y in range(2, 8):
            c = 'ash5' if y == 2 else ('ash4' if y < 5 else ('ash3' if y < 7 else 'ash6'))
            if x > w - 5 and y > 5:
                continue
            cv.px(x, y, c)
    for (x, y) in ((w - 3, 6), (w - 4, 7)):
        cv.px(x, y, 'ash3')
    for y in range(0, 10):                                          # the eye: iron rolled round the haft
        for x in range(0, 7):
            d = math.hypot(x - 3, (y - 4.5) * 0.8)
            if d <= 3.6:
                cv.px(x, y, 'ash5' if (x < 3 and y < 4) else ('ash3' if d > 2.6 else 'ash4'))
    rod(cv, 3, 8, 4, h - 2, 2.2, WOOD, grain=5, seed=1)              # the haft
    for y in range(h - 4, h - 1):
        cv.px(2, y, 'ashsoil2'); cv.px(5, y, 'ashsoil1')             # a flare at the butt
    rust(cv, 10, 3, w - 14, 4, 3, seed=2)
    return cv


def broad_axe(h=58):
    """A broad axe for hewing beams: a wide, chisel-edged bit flaring both ways, a short haft bent
    away from the flat side, the poll battered."""
    w = 38
    cv = Canvas(w, h)
    hx = 28
    rod(cv, hx, 14, hx + 4, h - 2, 2.2, WOOD, grain=6, seed=3)       # the haft, swept
    for y in range(0, 32):                                          # the head
        if y < 9:
            x0, x1 = hx - 6 - int(y * 1.6), hx + 5
        elif y < 19:
            x0, x1 = hx - 20 + (y - 9) // 3, hx + 5
        else:
            x0, x1 = hx - 20 + int((y - 19) * 0.4), hx - 8 + int((y - 19) * 0.9)
        x0 = max(0, x0)
        for x in range(x0, x1 + 1):
            if y < 12 and x > hx - 2:                               # the eye socket and poll
                c = 'ash3' if x == x1 else 'ash4'
            else:
                t = (x - x0) / max(1, x1 - x0)
                c = 'ash4' if t < 0.18 else ('ash3' if t < 0.5 else ('ash2' if t < 0.85 else 'ash1'))
                if t < 0.1:
                    c = 'ash5'                                      # the bevel
            if x == x0:
                c = 'ash6'                                          # the honed edge
            if y == 0 and x > x0:
                c = 'ash4'
            cv.px(x, y, c)
    for y in range(2, 10):
        cv.px(hx + 6, y, 'ash2')
    rust(cv, hx - 14, 6, 12, 18, 4, seed=4)
    return cv


def auger(h=62):
    """A T-handled auger: the cross handle of ash with worn ends, the shank, the twisted bit with its
    lead screw."""
    w = 34
    cv = Canvas(w, h)
    cx = w // 2
    rod(cv, 2, 4, w - 3, 4, 2.6, WOOD, grain=4, seed=5)
    for y in range(2, 7):
        cv.px(cx - 1, y, 'ash3'); cv.px(cx, y, 'ash4'); cv.px(cx + 1, y, 'ash2')   # the iron collar
    for y in range(7, h - 22):                                      # the shank
        cv.px(cx - 1, y, 'ash5'); cv.px(cx, y, 'ash4'); cv.px(cx + 1, y, 'ash2')
    for y in range(h - 22, h - 3):                                  # the twist
        ph = (y * 0.55) % 2.0
        for x in range(cx - 3, cx + 4):
            u = (x - cx) / 3.0
            c = 'ash6' if abs(u - (ph - 1.0)) < 0.35 else ('ash4' if u < 0.3 else 'ash2')
            cv.px(x, y, c)
    for k in range(3):
        cv.px(cx, h - 3 + k, 'ash5' if k < 2 else 'ash3')
    rust(cv, cx - 3, h - 20, 6, 16, 2, seed=6)
    return cv


def spokeshave(w=40):
    """A spokeshave: two long winged handles of dark wood, the iron blade set in the middle with its
    thumbscrews, the sole worn bright."""
    h = 12
    cv = Canvas(w, h)
    for x in range(w):
        t = abs(x - w / 2) / (w / 2)
        yc = 5 + 3 * t * t
        for y in range(int(yc - 2), int(yc + 2)):
            c = 'ashsoil5' if y < yc - 1 else ('ashsoil3' if y < yc + 1 else 'ashsoil1')
            cv.px(x, y, c)
    for x in range(w // 2 - 7, w // 2 + 8):
        cv.px(x, 3, 'ash6'); cv.px(x, 4, 'ash4'); cv.px(x, 8, 'ash6')
    for x in (w // 2 - 4, w // 2 + 4):
        cv.px(x, 1, 'ash5'); cv.px(x, 2, 'ash4'); cv.px(x + 1, 2, 'ash2')
    return cv


def wedges():
    """Three felling wedges of different sizes laid on a strap: iron, the heads mushroomed from the
    maul, rust in the dents."""
    cv = Canvas(40, 16)
    for i, (x0, L, hh) in enumerate(((1, 16, 7), (15, 13, 6), (27, 11, 5))):
        for x in range(L):
            t = x / (L - 1)
            top = int(round((1 - t) * hh * 0.5))
            bot = int(round(hh - (1 - t) * hh * 0.5)) + 6 - hh
            for y in range(6 - hh // 2 + int(t * hh * 0.4), 6 + hh // 2 + 2 - int(t * hh * 0.4)):
                c = 'ash5' if y < 7 - hh // 2 + int(t * hh * 0.4) + 1 else ('ash3' if y < 6 + hh // 4 else 'ash2')
                cv.px(x0 + x, y + 3, c)
        for y in range(4 - hh // 2 + 3, 9 + hh // 2 + 1):            # the mushroomed head
            cv.px(x0, y, 'ash4'); cv.px(x0 - 1 if x0 else 0, y, 'ash3')
        rust(cv, x0 + 2, 6, L - 4, 4, 2, seed=10 + i)
    return cv


def peavey(h=160):
    """A peavey for rolling logs: a long ash handle, the iron sleeve with its spike at the foot, the
    hooked dog hung from its hinge, the handle grey and checked with weather."""
    w = 26
    cv = Canvas(w, h)
    rod(cv, 16, 2, 12, h - 30, 2.6, WOOD, grain=7, seed=7)
    for y in range(h - 34, h - 6):                                  # the sleeve
        t = (y - (h - 34)) / 28
        xc = 12 - 0.15 * (y - (h - 34)) * 0.1
        r = 3.2 - 1.6 * max(0, t - 0.8) * 5
        for x in range(int(xc - 4), int(xc + 4)):
            u = (x + 0.5 - xc) / max(0.8, r)
            if abs(u) <= 1:
                cv.px(x, y, 'ash5' if u < -0.4 else ('ash3' if u < 0.4 else 'ash2'))
    for k in range(6):                                              # the spike
        cv.px(12, h - 6 + k, 'ash5' if k < 3 else 'ash4')
    for y in (h - 34, h - 26, h - 18):
        for x in range(8, 16):
            if cv.get(x, y)[3]:
                cv.px(x, y, 'ash6')
    hx, hy = 15, h - 30                                             # the hinge and the hook
    cv.px(hx, hy, 'ash6'); cv.px(hx + 1, hy, 'ash4'); cv.px(hx, hy + 1, 'ash3')
    for k in range(14):
        a = k / 13 * 2.3
        x = hx + 2 + int(round(8 * math.sin(a)))
        y = hy + 2 + int(round(10 * (1 - math.cos(a)) + k * 0.4))
        cv.px(x, y, 'ash4'); cv.px(x + 1, y, 'ash2'); cv.px(x, y - 1, 'ash5')
    rust(cv, 8, h - 32, 8, 24, 4, seed=8)
    return cv


def log_rule(h=96):
    """A log rule: a long flat stick of pale hardwood ruled with tally cuts, brass caps at both ends, a
    leather loop to hang it by."""
    w = 12
    cv = Canvas(w, h)
    for y in range(6, h):
        for x in range(3, 9):
            c = 'paper3' if x == 3 else ('paper2' if x < 7 else 'paper1')
            cv.px(x, y, c)
        if (y - 6) % 4 == 0:
            ln = 3 if (y - 6) % 20 == 0 else (2 if (y - 6) % 8 == 0 else 1)
            for x in range(4, 4 + ln):
                cv.px(x, y, 'ashsoil2')
    for yy in (6, 7, h - 2, h - 1):
        for x in range(3, 9):
            cv.px(x, yy, 'gold2' if x < 6 else 'gold1')
    for k in range(6):                                              # the loop
        cv.px(5 + (k in (1, 2, 3, 4)) * (2 if k in (2, 3) else 1) - 1, k, 'copper1' if k % 2 else 'copper2')
    return cv


def mallet(h=36):
    """A burl mallet: a round head of knotted wood, its faces bruised, a short haft through it."""
    w = 26
    cv = Canvas(w, h)
    m = ellipse_mask(w, 18, w / 2, 9, w / 2 - 1, 8)
    paint_round(cv, m, WOOD)
    for y in range(2, 16, 3):
        for x in range(4, w - 4):
            if K.hsh(x // 3, y, 4) < 0.3 and cv.get(x, y)[3]:
                cv.px(x, y, 'ashsoil2')                             # the burl's knots
    for y in range(3, 15):
        cv.px(1, y, 'ashsoil3'); cv.px(w - 2, y, 'ashsoil2')         # the bruised faces
    rod(cv, w / 2, 16, w / 2, h - 2, 2.0, WOOD, grain=4, seed=9)
    return cv


def tool_roll(w=60):
    """A leather tool roll unrolled on the bench: stitched pockets, the handles of chisels and gouges
    standing out of them (each its own wood and shape), the tie thong trailing."""
    h = 18
    cv = Canvas(w, h)
    for y in range(8, h):
        for x in range(w):
            c = 'copper2' if y == 8 else ('copper1' if y < h - 2 else 'char1')
            if x == 0:
                c = 'copper2'
            cv.px(x, y, c)
    stitches(cv, [(x, 10) for x in range(2, w - 2)], 'paper2')
    for x in range(6, w - 2, 7):                                     # the pocket seams
        stitches(cv, [(x, y) for y in range(10, h - 2)], 'paper2')
    handles = [('ashsoil5', 7, 2), ('ashsoil4', 9, 2), ('copper2', 6, 3), ('ashsoil5', 8, 2), ('ashsoil3', 10, 2),
               ('ashsoil4', 7, 3), ('copper3', 8, 2), ('ashsoil5', 6, 2)]
    for i, x in enumerate(range(2, w - 5, 7)):
        c, hl, r = handles[i % len(handles)]
        top = 10 - hl
        for y in range(top, 11):
            cv.px(x + 1, y, c)
            cv.px(x + 2, y, 'ashsoil2' if c != 'copper2' else 'copper0')
            if r == 3:
                cv.px(x, y, c)
        cv.px(x + 1, top, 'ashsoil6')
    for k in range(10):                                             # the thong
        cv.px(w - 1 - k // 2 + (k % 3 == 0), h - 1 - k // 4, 'copper1')
    return cv


def block_tackle(h=74):
    """A block and tackle hung from a beam hook: the wooden shell with its iron strap, the sheave
    showing, the rope reeved through it, its fall coiled and hitched."""
    w = 30
    cv = Canvas(w, h)
    for k in range(7):                                              # the hook
        a = k / 6 * 3.6
        cv.px(14 + int(round(3 * math.sin(a))), 1 + int(round(3 - 3 * math.cos(a))), 'ash5' if k < 3 else 'ash3')
    for y in range(8, 30):                                          # the shell
        t = (y - 8) / 22
        hw = 7 * math.sin(math.pi * (0.15 + 0.7 * t)) + 1
        for x in range(int(15 - hw), int(15 + hw) + 1):
            u = (x - 15) / hw
            c = 'ashsoil5' if u < -0.5 else ('ashsoil4' if u < 0.2 else ('ashsoil3' if u < 0.7 else 'ashsoil2'))
            cv.px(x, y, c)
    for y in range(6, 32):                                          # the iron strap
        cv.px(15, y, 'ash4'); cv.px(16, y, 'ash2')
    for y in range(13, 25):                                         # the sheave
        for x in range(11, 20):
            d = math.hypot(x - 15, y - 19)
            if d < 4.2:
                cv.px(x, y, 'char1' if d > 3.2 else ('ashsoil4' if d < 1.2 else 'ashsoil3'))
    for y in range(18, h - 16):                                     # the rope: two parts
        for xr in (9, 21):
            tw = (y + xr) % 3
            cv.px(xr, y, ('paper3', 'paper2', 'paper1')[tw]); cv.px(xr + 1, y, 'paper1')
    for k in range(3):                                              # the hitched coil at the foot
        m = ellipse_mask(w, 18, w / 2, 9, 12 - k, 6 - k * 0.8) & ~ellipse_mask(w, 18, w / 2, 9, 9 - k, 3.5 - k * 0.6)
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            tw = (x + y) % 3
            cv.px(x, h - 18 + y, ('paper3', 'paper2', 'paper1')[tw] if y < 9 else ('paper2', 'paper1', 'paper0')[tw])
    return cv


def rope_hank(h=40):
    """A hank of hemp rope hung on a peg: seven turns, each a long teardrop loop falling from the peg
    (wider and deeper ones behind, narrower in front), laid strand by strand with the twist showing, two
    lashing wraps binding the neck under the peg."""
    w = 30
    cv = Canvas(w, h)
    cx, top = w / 2, 4
    for k in range(7):
        wk = 11.5 - k * 0.9 + (k % 2) * 0.6
        Lk = h - 6 - (k % 3) * 2 - k * 0.4
        front = k >= 4
        for i in range(160):
            a = i / 159 * 2 * math.pi
            x = cx + wk * math.sin(a) * math.sin(a / 2) ** 0.8 + (k - 3) * 0.35
            y = top + Lk * (1 - math.cos(a / 1.0)) / 2 if a <= math.pi else top + Lk * (1 - math.cos(a)) / 2
            tw = (i // 2 + k) % 3                                   # the lay of the twist
            lit = math.sin(a) < 0                                   # the left side of each loop faces the light
            c = ('paper3', 'paper2', 'paper1')[tw] if lit else ('paper2', 'paper1', 'paper0')[tw]
            if not front:
                c = ('paper1', 'paper0', 'paper0')[tw] if not lit else ('paper2', 'paper1', 'paper0')[tw]
            cv.px(int(x), int(y), c)
    for y in range(top + 2, top + 8):                               # the wraps
        for x in range(int(cx) - 3, int(cx) + 4):
            if cv.get(x, y)[3]:
                cv.px(x, y, 'paper4' if y in (top + 3, top + 6) else ('paper2' if x < cx else 'paper1'))
    for (dx, dy, c) in ((0, 0, 'ashsoil5'), (1, 0, 'ashsoil3'), (0, 1, 'ashsoil4'), (1, 1, 'ashsoil2'),
                        (0, 2, 'ashsoil3'), (1, 2, 'ashsoil1')):
        cv.px(int(cx) - 1 + dx, dy, c)                              # the peg
    return cv


def drawknife(w=46):
    """A drawknife hung on two nails: the long blade with its bright honed bevel along the bottom and the
    dark back, its ends bent down into tangs, two turned ash handles splayed below, a ferrule on each."""
    h = 20
    cv = Canvas(w, h)
    x0, x1 = 6, w - 7
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        yb = 4 + int(round(1.2 * math.sin(math.pi * t)))            # a slight belly to the edge
        cv.px(x, 2, 'ash4'); cv.px(x, 3, 'ash3')                    # the back
        for y in range(4, yb + 1):
            cv.px(x, y, 'ash2')
        cv.px(x, yb + 1, 'ash6' if x % 5 else 'ash5')               # the bevel catching the light
        cv.px(x, yb + 2, 'ash4')
    rust(cv, x0 + 3, 2, x1 - x0 - 6, 2, 3, seed=3)
    for side, xe in ((-1, x0), (1, x1)):                            # tangs and handles
        for k in range(4):
            cv.px(xe + side * (k // 2), 3 + k, 'ash3')
        hx, hy = xe + side * 2, 7
        cv.px(hx, hy, 'gold2'); cv.px(hx + side, hy, 'gold1')       # the ferrule
        rod(cv, hx, hy + 1, hx + side * 4, h - 1, 1.7, WOOD, grain=4, seed=side + 5)
    return cv


# ---------------------------------------------------------------- clothing, leather, furs
def coat_on_peg(h=84):
    """A wool mackinaw hung by its loop: red and black buffalo check (the dark bands crossing, darkest
    where they meet), shaded round the body, the collar turned up, horn buttons, one sleeve fallen
    forward, a mended patch of grey wool at the elbow, the hem frayed."""
    w = 46
    cv = Canvas(w, h)
    RED = ['scarlet0', 'scarlet0', 'scarlet1', 'scarlet2', 'scarlet3']
    BLK = ['char0', 'char0', 'char1', 'char2', 'ash1']

    def cloth(x, y, sh):
        bx, by = (x // 4) % 2, (y // 4) % 2
        if bx and by:
            ramp, base = BLK, 1
        elif bx or by:
            ramp, base = (BLK, 2) if (x + y) % 2 else (RED, 1)       # half tone where one band crosses
        else:
            ramp, base = RED, 2
        return ramp[max(0, min(4, base + sh))]

    for y in range(4, h):
        t = (y - 4) / (h - 4)
        hw = 9 + 12 * min(1.0, t * 3) + 2 * t
        for x in range(int(w / 2 - hw), int(w / 2 + hw) + 1):
            u = (x - w / 2) / hw
            sh = 1 if u < -0.5 else (-1 if u > 0.55 else 0)
            if y > h - 3:
                sh = -1
            if (abs(x - w / 2 - 4) < 1 and y > 20) or (abs(x - w / 2 + 7) < 1 and y > 40):
                sh -= 1                                             # folds
            if y == h - 1 and (x * 7) % 3 == 0:
                continue                                            # the frayed hem
            cv.px(x, y, cloth(x, y, sh))
    for y in range(4, 14):                                          # the collar, turned up
        for x in range(int(w / 2 - 9 + (y - 4) * 0.3), int(w / 2 + 9 - (y - 4) * 0.3)):
            cv.px(x, y, cloth(x, y, 1 if x < w / 2 else 0))
    for y in range(14, h - 1):                                      # the front edge, overlapping
        cv.px(int(w / 2), y, 'char0'); cv.px(int(w / 2) + 1, y, cloth(int(w / 2) + 1, y, 1))
    for y in range(20, h - 8, 11):                                  # horn buttons
        cv.px(int(w / 2) + 3, y, 'paper3'); cv.px(int(w / 2) + 4, y, 'paper1'); cv.px(int(w / 2) + 3, y + 1, 'paper0')
    for y in range(16, h - 10):                                     # the fallen sleeve
        x = 5 + int((y - 16) * 0.12)
        for k in range(9):
            sh = 1 if k < 3 else (0 if k < 6 else -1)
            cv.px(x + k, y, cloth(x + k, y, sh))
        cv.px(x + 9, y, 'char0')
    for y in range(h - 13, h - 9):
        for x in range(6, 15):
            cv.px(x, y, cloth(x, y, 1 if y == h - 13 else 0))       # the cuff turned back
    for y in range(36, 44):                                         # the patch, stitched round
        for x in range(30, 37):
            edge = y in (36, 43) or x in (30, 36)
            cv.px(x, y, ('paper2' if (x + y) % 2 else 'ash1') if edge else ('ash3' if x < 33 else 'ash2'))
    cv.px(w // 2, 1, 'paper2'); cv.px(w // 2, 2, 'paper1'); cv.px(w // 2, 3, 'paper2')
    return cv


def felt_hat(w=30):
    """A battered felt hat with a dented crown, a band of plaited bark and a feather."""
    h = 16
    cv = Canvas(w, h)
    m = ellipse_mask(w, h, w / 2, h - 4, w / 2 - 1, 3.2)
    crown = ellipse_mask(w, h, w / 2, 8, w / 2 - 7, 7.5) & (np.mgrid[0:h, 0:w][0] < h - 4)
    for msk in (m, crown):
        paint_round(cv, msk, FELT)
    for x in range(int(w / 2 - 6), int(w / 2 + 7)):
        cv.px(x, h - 6, 'copper2' if x % 2 else 'copper1'); cv.px(x, h - 7, 'copper1')
    for x in range(int(w / 2 - 2), int(w / 2 + 2)):
        cv.px(x, 2, 'char0')                                        # the dent
    for k in range(7):
        cv.px(w // 2 + 6 + k // 2, h - 8 - k, 'spirit3' if k < 5 else 'spirit4')
    return cv


def boots(w=44):
    """A pair of worn leather boots, one stood upright, one slumped against it: tall shafts creased at
    the ankle, the toes rounded and scuffed pale, rawhide laces through iron eyelets left loose, thick
    soles with hobnails, a heel."""
    h = 34
    cv = Canvas(w, h)

    def boot(x0, y0, lean):
        for y in range(0, 26):                                      # the shaft and foot
            sx = x0 + int(round(lean * (26 - y) / 26))
            for x in range(0, 10):
                u = x / 9
                c = LEATHER[4] if u < 0.2 else (LEATHER[3] if u < 0.45 else (LEATHER[2] if u < 0.8 else LEATHER[1]))
                if y in (17, 18) and 1 < x < 9:
                    c = LEATHER[1] if y == 17 else LEATHER[3]       # the ankle crease
                if y in (8,) and 2 < x < 8:
                    c = LEATHER[2]
                cv.px(sx + x, y0 + y, c)
            if y == 0:
                for x in range(-1, 11):
                    cv.px(sx + x, y0, LEATHER[3] if x < 5 else LEATHER[2])   # the rolled top
        for y in range(19, 27):                                     # the toe, rounded
            for x in range(10, 19):
                d = ((x - 10) / 8.5) ** 2 + ((y - 27) / 7.5) ** 2
                if d <= 1:
                    c = LEATHER[4] if (y < 22 and x < 15) else (LEATHER[2] if d < 0.6 else LEATHER[1])
                    if d < 0.25 and y < 25:
                        c = 'ashsoil4'                              # the scuffed cap
                    cv.px(x0 + x, y0 + y, c)
        for x in range(-1, 19):                                     # sole and heel
            cv.px(x0 + x, y0 + 27, 'char1')
            cv.px(x0 + x, y0 + 28, 'ash3' if x % 3 == 1 else 'char0')        # hobnails
        for x in range(-1, 5):
            cv.px(x0 + x, y0 + 29, 'char0')
        for k, y in enumerate(range(3, 19, 3)):                     # eyelets and the loose lace
            sx = x0 + int(round(lean * (26 - y) / 26))
            cv.px(sx + 8, y0 + y, 'ash4'); cv.px(sx + 9, y0 + y + 1, 'paper2')
        for k in range(6):
            cv.px(x0 + 11 + k // 2, y0 + 3 + k * 2, 'paper2' if k % 2 else 'paper1')
    boot(22, 4, 4)
    boot(2, 4, 0)
    return cv


def fur_pelt(h=72, kind='grey', seed=0):
    """A pelt stretched and hung by its nose: the four legs spread, the tail, the fur painted in strokes
    lit from the upper left, the paler belly line and darker spine."""
    w = 40
    rng = random.Random(seed)
    cv = Canvas(w, h)
    ramp = {'grey': ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'paper3'],
            'brown': ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'paper2']}[kind]
    m = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    body = ((xx + 0.5 - w / 2) / 10.5) ** 2 + ((yy + 0.5 - h * 0.45) / (h * 0.33)) ** 2 <= 1
    head = ((xx + 0.5 - w / 2) / 5) ** 2 + ((yy + 0.5 - 7) / 6) ** 2 <= 1
    m |= body | head
    for (sx, sy, ex, ey) in ((w / 2 - 8, h * 0.25, 3, h * 0.18), (w / 2 + 8, h * 0.25, w - 4, h * 0.18),
                             (w / 2 - 8, h * 0.64, 3, h * 0.76), (w / 2 + 8, h * 0.64, w - 4, h * 0.76)):
        for t in np.linspace(0, 1, 30):
            x, y = sx + (ex - sx) * t, sy + (ey - sy) * t
            r = 3.2 - 1.6 * t
            m |= ((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2) <= r * r
    for t in np.linspace(0, 1, 30):                                 # the tail
        x, y = w / 2 + 2 * math.sin(t * 3), h * 0.76 + t * h * 0.22
        m |= ((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2) <= (3.0 - t * 1.5) ** 2
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        u = (x - w / 2) / 12
        b = 0.55 - 0.35 * u - 0.15 * (y / h)
        if abs(x - w / 2) < 1.2 and 10 < y < h * 0.75:
            b -= 0.3                                                # the darker spine
        stroke = K.hsh((x - y // 2) // 1, y // 3, seed) < 0.28 and (x + y) % 2 == 0
        if stroke:
            b -= 0.22
        if not m[min(h - 1, y + 1), x] or not m[y, min(w - 1, x + 1)]:
            b -= 0.3
        cv.px(x, y, _pick(ramp, max(0.0, min(1.0, b))))
    for (x, y) in ((w // 2 - 2, 6), (w // 2 + 2, 6)):
        cv.px(x, y, 'char0')                                        # the eye holes
    for y in range(0, 3):
        cv.px(w // 2, y, 'paper1')
    for x in range(w // 2 - 1, w // 2 + 2):                         # the tips of the guard hair along the top edge
        cv.px(x, 2, ramp[-1])
    return cv


def snowshoes(h=70):
    """A pair of snowshoes hung on one nail: bent-ash frames, rawhide lacing woven in a diamond mesh, the
    toe cord and the leather binding, one shoe half behind the other."""
    w = 44
    cv = Canvas(w, h)

    def shoe(cx, top, hh, ww):
        yy, xx = np.mgrid[0:h, 0:w]
        t = (yy + 0.5 - top) / hh
        hw = np.where(t < 0.35, ww * np.sqrt(np.clip(t / 0.35, 0, 1)) * 0.5,
                      ww * 0.5 * np.clip(1 - (t - 0.35) / 0.65, 0, 1) ** 0.7)
        inside = (t >= 0) & (t <= 1) & (np.abs(xx + 0.5 - cx) <= hw)
        inner = (t >= 0.04) & (t <= 0.95) & (np.abs(xx + 0.5 - cx) <= hw - 2)
        frame = inside & ~inner
        ys, xs = np.nonzero(inner)
        for y, x in zip(ys, xs):
            d1 = (x + y) % 5 == 0
            d2 = (x - y) % 5 == 0
            if d1 or d2:
                cv.px(x, y, 'paper3' if d1 else 'paper2')
            elif cv.get(x, y)[3] == 0:
                pass
        ys, xs = np.nonzero(frame)
        for y, x in zip(ys, xs):
            left = x < cx
            cv.px(x, y, 'ashsoil5' if left and y < top + hh * 0.5 else ('ashsoil4' if left else 'ashsoil2'))
        for yb in (top + int(hh * 0.3), top + int(hh * 0.62)):      # the crossbars
            for x in range(int(cx - ww / 2), int(cx + ww / 2)):
                if inside[yb, x]:
                    cv.px(x, yb, 'ashsoil4'); cv.px(x, yb + 1, 'ashsoil2')
        for y in range(top + int(hh * 0.36), top + int(hh * 0.5)):  # the binding
            for x in range(int(cx - 4), int(cx + 4)):
                cv.px(x, y, 'copper2' if y == top + int(hh * 0.36) else ('copper1' if x < cx + 2 else 'copper0'))
    sw = w * 0.5
    shoe(w * 0.64, 4, h - 6, sw)
    shoe(w * 0.39, 1, h - 8, sw)
    for y in range(0, 4):
        cv.px(int(w * 0.48), y, 'paper2')
    return cv


# ---------------------------------------------------------------- wood things
def kuksa(w=18, seed=0, loop=True):
    """A kuksa: a cup carved from a birch burl, deep, with a loop handle, the grain swirling round the
    burl, the rim smooth from lips."""
    rng = random.Random(seed)
    h = int(w * 0.8)
    cv = Canvas(w + 6, h)
    m = ellipse_mask(w, h * 2, w / 2, 1, w / 2 - 0.5, h - 1)[:h]
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        u = (x - w / 2) / (w / 2)
        b = 0.7 - 0.45 * u - 0.25 * (y / h)
        if ((x * 0.6 + y * 1.4 + 1.5 * math.sin(x * 0.5)) % 2.6) < 0.8:
            b -= 0.28                                               # the swirling burl grain
        cv.px(x, y, _pick(['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], max(0, min(1, b))))
    for x in range(1, w - 1):
        cv.px(x, 0, 'wood5' if x < w * 0.6 else 'wood4')
        cv.px(x, 1, 'wood1' if 2 < x < w - 3 else 'wood3')    # the dark of the cup inside
    if loop:
        for k in range(10):                                         # the loop handle
            a = k / 9 * math.pi
            cv.px(int(w - 1 + 3.5 * math.sin(a)), int(2 + 3 * (1 - math.cos(a))), 'wood4' if k < 5 else 'wood2')
    return cv


def spoon_rack(w=64, seed=0):
    """A wall rack of carved spoons and two kuksas: a plank with a slotted rail, spoons of different
    shapes (ladle, eating spoon, stirrer, a crooked one) and the cups hung on pegs."""
    rng = random.Random(seed)
    h = 40
    cv = Canvas(w, h)
    slab(cv, 0, 0, w, 6, GREYWOOD, seed=seed)
    slab(cv, 0, 26, w, 4, GREYWOOD, seed=seed + 1)
    for x in range(0, w, 7):
        cv.px(x + 3, 2, 'char1')                                    # the slots
    shapes = [(18, 5, 4), (22, 4, 3), (16, 3, 3), (20, 6, 5), (24, 3, 2)]
    for i, x in enumerate(range(4, w - 26, 7)):
        L, bw, bh = shapes[i % len(shapes)]
        crook = (i == 3)
        for y in range(3, 3 + L):
            xx = x + (int((y - 3) * 0.15) if crook else 0)
            cv.px(xx, y, 'wood5'); cv.px(xx + 1, y, 'wood3')
        bm = ellipse_mask(bw * 2 + 1, bh * 2 + 2, bw + 0.5, bh + 1, bw, bh + 0.5)
        ys, xs = np.nonzero(bm)
        for y, xb in zip(ys, xs):
            u = (xb - bw) / max(1, bw)
            cv.px(x - bw + 1 + xb, 3 + L + y - 1, 'wood5' if u < -0.3 else ('wood4' if u < 0.4 else 'wood2'))
    for k, (x, sd) in enumerate(((w - 24, 1), (w - 12, 2))):
        cv.px(x + 4, 6, 'ash5'); cv.px(x + 4, 7, 'ash3')            # the pegs
        kk = kuksa(10 + 2 * k, sd)
        cv.blit(kk, x - 2, 8 + 2 * k)
    return cv


def carved_bird(w=18):
    """A whittled bird on a twig base, its knife facets catching the light, an eye burned in."""
    h = 16
    cv = Canvas(w, h)
    m = ellipse_mask(w, h, w * 0.5, h * 0.48, w * 0.36, h * 0.26)
    m |= ellipse_mask(w, h, w * 0.78, h * 0.3, 3, 3)
    yy, xx = np.mgrid[0:h, 0:w]
    m |= (xx < w * 0.25) & (np.abs(yy - h * 0.42 + (w * 0.25 - xx) * 0.4) < 1.5) & (xx > 0)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        f = ((x + 2 * y) // 3) % 3                                  # knife facets
        b = 0.75 - 0.4 * (y / h) - 0.2 * (x / w) - (0.18 if f == 0 else 0)
        cv.px(x, y, _pick(['wood3', 'wood4', 'wood5', 'wood6'], max(0, min(1, b))))
    cv.px(int(w * 0.82), int(h * 0.27), 'char0')
    cv.px(w - 1, int(h * 0.32), 'wood3')                         # the beak
    for x in range(2, w - 3):
        cv.px(x, h - 2, 'wood3'); cv.px(x, h - 1, 'wood1')
    for x in (int(w * 0.45), int(w * 0.6)):
        cv.px(x, h - 4, 'wood2'); cv.px(x, h - 3, 'wood2')
    return cv


def wall_shelf(w, seed=0):
    """A thick shelf board with its grain and a knot, on two forged iron brackets."""
    cv = Canvas(w, 14)
    slab(cv, 0, 0, w, 5, GREYWOOD, seed=seed)
    for x0 in (5, w - 9):
        for k in range(9):
            cv.px(x0 + k // 2, 5 + k, 'ash3'); cv.px(x0 + 1 + k // 2, 5 + k, 'ash1')
            cv.px(x0, 5 + k, 'ash2')
        cv.px(x0, 5, 'ash5')
    return cv


def peg_rail(w, pegs, seed=0):
    """A plank rail with turned pegs."""
    cv = Canvas(w, 10)
    slab(cv, 0, 2, w, 6, GREYWOOD, seed=seed)
    for x in pegs:
        for (dx, dy, c) in ((0, 3, 'ashsoil6'), (1, 3, 'ashsoil4'), (0, 4, 'ashsoil5'), (1, 4, 'ashsoil2'),
                            (2, 4, 'ashsoil2'), (0, 5, 'ashsoil3'), (1, 5, 'ashsoil1')):
            cv.px(x + dx, dy, c)
    return cv


def books(w=30):
    """Three old books leant together: cracked leather spines with raised bands, gilt worn to brown,
    the page edges foxed."""
    h = 24
    cv = Canvas(w, h)
    specs = [(0, 8, 22, LEATHER), (8, 7, 19, ['char1', 'mistberry0', 'mistberry1', 'mistberry2', 'mistberry2', 'mistberry3']),
             (15, 9, 23, ['char1', 'ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil3', 'ashsoil4'])]
    for (x0, bw, bh, rp) in specs:
        for y in range(h - bh, h):
            for x in range(x0, x0 + bw):
                u = (x - x0) / (bw - 1)
                c = rp[4] if u < 0.2 else (rp[3] if u < 0.6 else rp[2])
                if (y - (h - bh)) in (3, 4, bh - 5) and 0 < x - x0 < bw - 1:
                    c = rp[5] if y % 2 else rp[4]                   # raised bands
                cv.px(x, y, c)
        for x in range(x0 + 1, x0 + bw - 1):
            cv.px(x, h - bh, 'paper2' if x % 3 else 'paper1')       # foxed page edges on top
        cv.px(x0 + bw // 2, h - bh + 8, 'gold1'); cv.px(x0 + bw // 2 + 1, h - bh + 8, 'gold0')
    for x in range(24, w):                                          # one more lying flat
        for y in range(h - 5, h):
            cv.px(x, y, 'ashsoil3' if y > h - 5 else 'paper2')
    return cv


def folded_blankets(w=38):
    """Two folded wool blankets on a shelf: a striped trade blanket on a plain grey one, the folds
    rounded, a fringe hanging."""
    h = 20
    cv = Canvas(w, h)
    stripes = {3: 'spirit2', 4: 'spirit2', 7: 'lamp1', 8: 'lamp1'}
    for (y0, hh, ramp, st) in ((10, 10, ['ash2', 'ash3', 'ash4', 'ash5'], False),
                               (1, 9, ['paper1', 'paper2', 'paper3', 'paper4'], True)):
        for y in range(y0, y0 + hh):
            for x in range(1, w - 1):
                v = (y - y0) / (hh - 1)
                c = ramp[3] if v < 0.15 else (ramp[2] if v < 0.65 else ramp[1])
                if x < 3 or x > w - 4:
                    c = ramp[2] if x < 3 else ramp[0]               # the rounded fold
                if st and (x // 1) in () or (st and (x - 4) % 14 in stripes and 2 < x < w - 3):
                    c = stripes[(x - 4) % 14]
                if y == y0 + hh - 1:
                    c = ramp[0]
                cv.px(x, y, c)
    for x in range(4, w - 4, 2):
        cv.px(x, h - 1, 'ash3')                                     # the fringe
    return cv


def woven_basket(w, h, fill=None, handle=True, seed=0):
    """A basket of split ash woven over and under round stakes: each weaver passes in front of one stake
    and behind the next, the rows offset; a braided rim; a bent handle. fill(cv, w, top) paints what is
    in it above the rim."""
    H = h + (8 if handle else 0)
    cv = Canvas(w, H)
    top = H - h
    stakes = list(range(2, w - 1, 4))
    for y in range(top + 3, H):
        t = (y - top) / h
        inset = int(round(t * t * 3))
        row = (y - top - 3) // 2
        for x in range(inset, w - inset):
            u = (x - w / 2) / (w / 2)
            front = ((x - 2) // 4 + row) % 2 == 0
            b = 0.62 - 0.4 * u
            if not front:
                b -= 0.35                                           # the weaver passing behind a stake
            if (y - top - 3) % 2 == 1:
                b -= 0.1
            if x in stakes and not front:
                b = 0.5 - 0.4 * u                                   # the stake showing
            if y == H - 1:
                b = 0.0
            cv.px(x, y, _pick(['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'paper2'], max(0, min(1, b))))
    for x in range(0, w):                                           # the braided rim
        k = x % 3
        cv.px(x, top + 1, ('paper2', 'ashsoil5', 'ashsoil4')[k])
        cv.px(x, top + 2, ('ashsoil3', 'paper1', 'ashsoil2')[k])
    if fill:
        fill(cv, w, top + 1)
    if handle:
        for i in range(60):
            a = i / 59 * math.pi
            x = w / 2 - (w / 2 - 3) * math.cos(a)
            y = top + 1 - (top + 0) * math.sin(a)
            cv.px(int(x), int(y), 'ashsoil5' if a < math.pi / 2 else 'ashsoil3')
            cv.px(int(x), int(y) + 1, 'ashsoil2')
    return cv


def fill_mushroom_heap(kind):
    import ash_props as PR

    def f(cv, w, top):
        rng = random.Random(hash(kind) % 1000)
        for i in range(max(3, w // 6)):
            m = PR.mushroom(9 + (i % 3) * 2, kind, seed=i, n=1).trim()[0]
            x = int(2 + (w - 4 - m.w) * (i + 0.5) / max(3, w // 6)) + rng.randint(-1, 1)
            cv.blit(m, x, top - m.h + 3 + rng.randint(0, 2))
    return f


def fill_berries(cv, w, top):
    for i in range(w * 2):
        x = 2 + (i * 7) % (w - 4)
        y = top - 1 - ((i * 3) % 4) // 2
        c = ('mistberry4', 'mistberry3', 'mistberry2', 'mistberry1')[(i * 5) % 4]
        cv.px(x, y, c)
        if i % 3 == 0:
            cv.px(x, y - 1, 'mistberry5' if (i % 6 == 0) else 'mistberry3')


def fill_kindling(cv, w, top):
    for i, x in enumerate(range(3, w - 3, 3)):
        hh = 6 + (i * 5) % 6
        for y in range(top - hh, top + 2):
            cv.px(x, y, 'ashsoil5' if i % 2 else 'ashsoil4'); cv.px(x + 1, y, 'ashsoil2')
        cv.px(x, top - hh, 'paper3')


# ---------------------------------------------------------------- syrup, without glass
def sap_bucket(w=24, h=24, seed=0):
    """A birch-bark sap bucket: the white bark folded and stitched with split root at the seams, its
    dark lenticels, a rim bound with a hoop of withy, a wire bail, the amber sap catching the light."""
    rng = random.Random(seed)
    H = h + 6
    cv = Canvas(w, H)
    for y in range(6, H):
        t = (y - 6) / h
        inset = int(round(t * 2))
        for x in range(inset, w - inset):
            u = (x - w / 2) / (w / 2)
            c = _pick(BIRCH, max(0, min(1, 0.75 - 0.55 * u)))
            if (y * 3 + x // 4) % 7 == 0 and 1 < x < w - 2 and rng.random() < 0.8:
                c = 'char1' if rng.random() < 0.6 else 'ash2'      # lenticels, short dark dashes
                if x + 1 < w - inset:
                    cv.px(x + 1, y, c)
            if y == H - 1:
                c = 'ash2'
            cv.px(x, y, c)
    for y in range(8, H - 1):                                       # the stitched seam
        cv.px(int(w * 0.3), y, 'ashsoil2' if y % 2 else 'ashsoil4')
    for x in range(0, w):                                           # the withy hoop
        cv.px(x, 6, 'ashsoil5' if x < w * 0.6 else 'ashsoil4'); cv.px(x, 7, 'ashsoil2')
    for x in range(2, w - 2):                                       # the sap
        cv.px(x, 5, 'lamp3' if x < w * 0.4 else 'lamp2')
    cv.px(4, 5, 'lamp4')
    for i in range(40):                                             # the bail
        a = i / 39 * math.pi
        cv.px(int(w / 2 - (w / 2 - 1) * math.cos(a)), int(6 - 6 * math.sin(a)), 'ash5' if a < 1.6 else 'ash3')
    return cv


def wax_keg(w=26, h=32, seed=0):
    """A small keg of syrup: staves of ash bound with two iron hoops, the bung sealed with violet wax
    and a mark burned into the head, a rope handle."""
    cv = Canvas(w, h)
    for y in range(3, h):
        t = (y - 3) / (h - 4)
        bulge = 1.6 * math.sin(math.pi * t)
        x0, x1 = 2 - bulge, w - 2 + bulge
        for x in range(int(x0), int(x1)):
            u = (x - w / 2) / ((x1 - x0) / 2)
            stave = (x - int(x0)) % 5 == 0
            c = _pick(WOOD, max(0, min(1, 0.68 - 0.5 * u)))
            if stave:
                c = 'ashsoil1'
            cv.px(x, y, c)
    for yh in (6, h - 6):                                           # the hoops
        for x in range(0, w):
            if cv.get(x, yh)[3]:
                cv.px(x, yh, 'ash5' if x < w * 0.4 else 'ash3'); cv.px(x, yh + 1, 'ash2')
    rust(cv, 2, 5, w - 4, h - 10, 3, seed=seed, on=lambda x, y: y in (6, 7, h - 6, h - 5))
    for x in range(3, w - 3):                                       # the head, seen at the top
        cv.px(x, 2, 'ashsoil5'); cv.px(x, 3, 'ashsoil4')
    for (dx, dy, c) in ((0, 0, 'spirit3'), (1, 0, 'spirit4'), (2, 0, 'spirit2'), (0, 1, 'spirit2'), (1, 1, 'spirit2'),
                        (2, 1, 'spirit1'), (-1, 1, 'spirit1'), (3, 1, 'spirit1')):
        cv.px(w // 2 - 1 + dx, 0 + dy, c)                           # the wax seal over the bung
    for (dx, dy) in ((0, 0), (1, 1), (2, 0), (1, -1)):              # the burned mark (an ash leaf)
        cv.px(w // 2 - 1 + dx, h // 2 + dy, 'char1')
    for k in range(9):                                              # the rope handle
        cv.px(w - 2 + (1 if 2 < k < 7 else 0), 9 + k, 'paper2' if k % 2 else 'paper1')
    return cv


def cask_frames(w=64, h=46, n=12, seed=0):
    """A tapped cask of ash syrup lying on its cradle, seen three-quarter: the bellied staves running
    away to the right under three iron hoops (rust in the joints), the near head toward us with its
    boards and chime, a whittled spigot with its key, a burned mark, and a drop that swells on the lip,
    falls under gravity and lands in the tin cup below. n frames at 12 fps."""
    import ash_phys as P
    H = h + 16
    base = Canvas(w, H)
    R = h / 2 - 2
    hx, cy = R * 0.45 + 2, h / 2                                    # the near head: an ellipse, narrow
    tail = w - 6
    for x in range(int(hx), tail):                                  # the body
        t = (x - hx) / (tail - hx)
        rr = R * (1 + 0.08 * math.sin(math.pi * t))
        for y in range(int(cy - rr), int(cy + rr) + 1):
            v = (y + 0.5 - cy) / rr
            if abs(v) > 1:
                continue
            c = _pick(WOOD, max(0, min(1, 0.72 - 0.62 * v - 0.12 * t)))
            if abs((v * 6) % 1.0) < 0.12:
                c = 'wood1'                                         # the stave joints
            base.px(x, y, c)
    for xh in (int(hx + 5), int(hx + (tail - hx) * 0.55), tail - 5):        # hoops
        for y in range(int(cy - R * 1.08), int(cy + R * 1.08) + 1):
            if base.get(xh, y)[3]:
                v = (y - cy) / R
                base.px(xh, y, 'ash5' if v < -0.4 else ('ash3' if v < 0.4 else 'ash2'))
                base.px(xh + 1, y, 'ash1')
    rust(base, int(hx) + 4, int(cy - R), tail - int(hx), int(2 * R), 6, seed=seed,
         on=lambda x, y: base.get(x - 1, y)[:3] in ((90, 88, 98), (66, 64, 74)) or base.get(x, y)[:3] == (46, 44, 54))
    ax = R * 0.45
    for y in range(int(cy - R), int(cy + R) + 1):                   # the head
        for x in range(int(hx - ax) - 1, int(hx + ax) + 2):
            d = math.hypot((x + 0.5 - hx) / ax, (y + 0.5 - cy) / R)
            if d > 1:
                continue
            if d > 0.86:
                c = 'ash4' if (y < cy) else 'ash2'                  # the chime hoop
            else:
                c = _pick(WOOD, max(0, min(1, 0.62 - 0.3 * (y - cy) / R)))
                if int(y + 0.5 - cy + R) % 6 == 0:
                    c = 'wood2'                                     # the head's boards
            base.px(x, y, c)
    for (dx, dy) in ((0, 0), (1, 1), (2, 0), (1, -1), (1, 2)):
        base.px(int(hx) - 1 + dx, int(cy) - 9 + dy, 'wood1')        # the burned mark
    spx = int(hx) - 1
    sy0 = int(cy + R * 0.35)
    for x in range(spx - 6, spx + 1):                               # the spigot, standing out of the head
        for y in range(sy0, sy0 + 3):
            base.px(x, y, 'wood5' if y == sy0 else ('wood4' if y == sy0 + 1 else 'wood2'))
    for y in range(sy0 - 3, sy0):
        base.px(spx - 3, y, 'wood5'); base.px(spx - 2, y, 'wood3')  # the key
    for y in range(sy0 + 3, sy0 + 5):
        base.px(spx - 6, y, 'wood3'); base.px(spx - 5, y, 'wood2')  # the nozzle turned down
    for x in range(int(hx) - 2, w - 6):                             # the cradle
        for y in range(h - 3, h + 1):
            base.px(x, y, 'wood4' if y == h - 3 else ('wood3' if y < h else 'wood1'))
    for x0 in (int(hx), w - 14):
        for y in range(h - 3, H):
            base.px(x0, y, 'wood4'); base.px(x0 + 1, y, 'wood3'); base.px(x0 + 2, y, 'wood1')
    dx = spx - 6
    drip_y0 = sy0 + 5
    cup_y = H - 7
    for x in range(dx - 4, dx + 5):                                 # the tin cup on the floor
        for y in range(cup_y, H):
            base.px(x, y, 'ash5' if x < dx - 2 else ('ash4' if x < dx + 2 else 'ash2'))
        base.px(x, cup_y, 'ash6')
    for x in range(dx - 3, dx + 4):
        base.px(x, cup_y + 1, 'lamp2' if x < dx else 'lamp1')
    fps, T = 12, n / 12
    frames = []
    for f in range(n):
        cv = base.copy()
        t = f / fps
        if t < T * 0.6:                                             # the drop swells on the lip
            sw = t / (T * 0.6)
            cv.px(dx, drip_y0, 'lamp3')
            if sw > 0.45:
                cv.px(dx, drip_y0 + 1, 'lamp4')
            if sw > 0.8:
                cv.px(dx, drip_y0 + 2, 'lamp3'); cv.px(dx - 1, drip_y0 + 1, 'lamp2')
        else:                                                       # then falls under gravity
            tf = t - T * 0.6
            y = drip_y0 + 2 + 0.5 * P.G * 0.3 * tf * tf
            if y < cup_y:
                cv.px(dx, int(y), 'lamp4'); cv.px(dx, int(y) - 1, 'lamp2')
            else:
                cv.px(dx - 1, cup_y, 'lamp4'); cv.px(dx + 1, cup_y, 'lamp4'); cv.px(dx, cup_y - 1, 'lamp3')
        frames.append(cv)
    return frames


def iron_kettle(w=34):
    """A black cast-iron kettle: round belly with a seasoned sheen, the cast seam, a lid with a knob, a
    curved spout, the bail handle resting down, three stub legs, soot on the belly, rust at the rim."""
    h = int(w * 0.9)
    cv = Canvas(w + 8, h + 4)
    m = ellipse_mask(w + 8, h + 4, w / 2 + 4, h * 0.58, w / 2 - 1, h * 0.4)
    paint_round(cv, m, ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3'])
    for x in range(4, w + 4):
        if cv.get(x, int(h * 0.58))[3]:
            cv.px(x, int(h * 0.58), 'char1')                        # the cast seam
    for y in range(int(h * 0.35), int(h * 0.55)):                   # the sheen
        cv.px(int(w * 0.32), y, 'ash4')
    cv.px(int(w * 0.32) + 1, int(h * 0.38), 'ash5')
    lid = ellipse_mask(w + 8, h + 4, w / 2 + 4, h * 0.2, w * 0.3, 2.5)
    paint_round(cv, lid, ['char1', 'ash1', 'ash2', 'ash3'])
    for (dx, dy, c) in ((0, -2, 'ash3'), (1, -2, 'ash2'), (0, -3, 'ash4'), (1, -3, 'ash2')):
        cv.px(int(w / 2 + 4) + dx, int(h * 0.2) + dy, c)            # the knob
    for k in range(10):                                             # the spout
        x = w + 3 + k * 0.5
        y = h * 0.5 - k * 1.1
        cv.px(int(x), int(y), 'ash2'); cv.px(int(x) + 1, int(y), 'char1'); cv.px(int(x), int(y) - 1, 'ash3')
    for i in range(40):                                             # the bail, resting
        a = i / 39 * math.pi
        cv.px(int(w / 2 + 4 - (w / 2 - 2) * math.cos(a)), int(h * 0.3 - 4 * math.sin(a)), 'ash3' if a < 1.6 else 'ash1')
    for x in (int(w * 0.3), int(w * 0.5) + 4, int(w * 0.8) + 4):    # legs
        cv.px(x, h + 1, 'char1'); cv.px(x, h + 2, 'char0'); cv.px(x + 1, h + 1, 'char0')
    rust(cv, 6, int(h * 0.22), w - 4, 3, 3, seed=1)
    return cv


def skillet(w=40):
    """A cast-iron skillet hung by the hole in its handle: the pan face seen square on, its seasoned
    inside dark and glossy with a ring of light, the pour lips, the long handle."""
    D = w - 10
    h = D + 18
    cv = Canvas(w, h)
    for y in range(0, 18):                                          # the handle
        for x in range(w // 2 - 2, w // 2 + 3):
            c = 'ash2' if x < w // 2 else 'char1'
            if x == w // 2 - 2:
                c = 'ash3'
            cv.px(x, y, c)
    for y in range(2, 6):
        cv.px(w // 2, y, 'char0')                                   # the hanging hole
    cx, cy, R = w / 2, 18 + D / 2, D / 2
    for y in range(18, h):
        for x in range(w):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d > R:
                continue
            u, v = (x + 0.5 - cx) / R, (y + 0.5 - cy) / R
            if d > R - 2.5:
                c = 'ash3' if (u + v) < -0.4 else ('ash2' if (u + v) < 0.4 else 'char1')
            else:
                c = 'char1' if (u + v) > -0.2 else 'char2'
                if abs(d - R * 0.62) < 0.6 and (u + v) < -0.3:
                    c = 'ash3'                                      # the ring of light in the seasoning
            cv.px(x, y, c)
    for (x, y) in ((int(cx - R) + 1, int(cy) - 3), (int(cx + R) - 2, int(cy) - 3)):
        cv.px(x, y, 'ash4')                                         # the pour lips
    rust(cv, int(cx - R), int(cy + R * 0.3), int(2 * R), int(R * 0.6), 3, seed=3,
         on=lambda x, y: math.hypot(x + 0.5 - cx, y + 0.5 - cy) > R - 2.5)
    return cv


def antlers(w=46):
    """A shed antler pair mounted on a bark-edged plaque: tines tapering, the burr rough at the base,
    pale tips, the shaft darker where it was handled."""
    h = 30
    cv = Canvas(w, h)
    for y in range(18, 29):                                         # the plaque
        for x in range(w // 2 - 7, w // 2 + 8):
            d = ((x - w / 2) / 7.5) ** 2 + ((y - 23.5) / 5.5) ** 2
            if d <= 1:
                cv.px(x, y, 'ash2' if d > 0.75 else ('ashsoil5' if x < w / 2 else 'ashsoil4'))
    for side in (-1, 1):
        pts = []
        for i in range(40):
            t = i / 39
            x = w / 2 + side * (3 + 18 * math.sin(t * 1.4))
            y = 21 - 18 * t + 4 * t * t
            pts.append((x, y, 2.0 - 1.2 * t))
        for (x, y, r) in pts:
            for yy in range(int(y - r), int(y + r) + 1):
                for xx in range(int(x - r), int(x + r) + 1):
                    if (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r:
                        up = yy < y
                        cv.px(xx, yy, 'paper3' if up else 'paper1')
        for (ti, L) in ((12, 8), (22, 7), (31, 5)):                 # the tines
            x0, y0, _ = pts[ti]
            for k in range(L):
                xx = int(x0 + side * k * 0.25)
                yy = int(y0 - k)
                cv.px(xx, yy, 'paper3' if k < L - 2 else 'paper4'); cv.px(xx + side, yy, 'paper1')
        bx = int(w / 2 + side * 4)
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (-1, 0)):
            cv.px(bx + dx, 20 + dy, 'paper0')                       # the burr
    return cv


def oil_lantern(h=34, flame=(0.0, 1.0)):
    """A tin oil lantern: the ring and bail, the vented cap, the wire guard round the chimney glass with
    the flame inside (flame = (lean px, height 0..1.3)), the oil fount below with a dent and rust."""
    lean, ht = flame
    w = 20
    cv = Canvas(w, h)
    cx = w // 2
    for i in range(16):                                             # the bail ring
        a = i / 15 * math.pi
        cv.px(int(cx - 5 * math.cos(a)), int(4 - 4 * math.sin(a)), 'ash5' if a < 1.6 else 'ash3')
    for y in range(4, 9):                                           # the cap
        hw = 2 + (y - 4)
        for x in range(cx - hw, cx + hw + 1):
            cv.px(x, y, 'ash5' if x < cx - 1 else ('ash4' if x < cx + 2 else 'ash2'))
    for x in range(cx - 6, cx + 7, 3):
        cv.px(x, 8, 'char1')                                        # vents
    gt, gb = 9, h - 9
    for y in range(gt, gb):                                         # the glass globe: lit from within
        t = (y - gt) / (gb - gt)
        hw = 4 + 2.2 * math.sin(math.pi * t)
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x - cx) / hw
            g = (1 - abs(u)) * (1 - abs(t - 0.6) * 1.2)
            c = 'lamp3' if g > 0.45 else ('lamp2' if g > 0.2 else 'lamp1')
            if abs(u) > 0.85:
                c = 'ash3' if u < 0 else 'ash1'
            cv.px(x, y, c)
    fh = max(2, int(round(6 * ht)))                                 # the flame
    for k in range(fh):
        t = k / fh
        x = cx + int(round(lean * t * t))
        y = gb - 4 - k
        cv.px(x, y, 'lamp5' if t < 0.6 else 'lamp4')
        if t < 0.35:
            cv.px(x - 1, y, 'lamp4'); cv.px(x + 1, y, 'lamp4')
    for y in range(gt, gb):                                         # the wire guard
        for x in (cx - 6, cx + 6, cx):
            if (y - gt) % 1 == 0 and cv.get(x, y)[3]:
                cv.px(x, y, 'ash2' if x != cx else ('ash3' if y % 4 == 0 else cv.get(x, y)[:3] and 'ash2'))
    for x in range(cx - 6, cx + 7):
        cv.px(x, gt + (gb - gt) // 2, 'ash3')
    for y in range(gb, h):                                          # the fount
        for x in range(cx - 7, cx + 8):
            u = (x - cx) / 7
            c = 'ash5' if u < -0.5 else ('ash4' if u < 0.2 else ('ash3' if u < 0.7 else 'ash2'))
            if y == h - 1:
                c = 'ash1'
            cv.px(x, y, c)
    cv.px(cx + 3, gb + 3, 'ash2'); cv.px(cx + 4, gb + 3, 'ash3')    # a dent
    rust(cv, cx - 6, gb + 1, 12, h - gb - 2, 2, seed=5)
    for x in range(cx - 1, cx + 2):                                 # the wick key
        cv.px(x + 6, gb + 1, 'gold2')
    return cv


def candle_holder(h=22, flame=(0.0, 1.0)):
    """A tallow candle in a forged iron pricket with a drip pan, wax run down its side; flame = (lean,
    height)."""
    lean, ht = flame
    w = 14
    cv = Canvas(w, h)
    cx = w // 2
    for x in range(1, w - 1):
        cv.px(x, h - 3, 'ash4' if x < cx else 'ash2'); cv.px(x, h - 2, 'ash1')
    cv.px(0, h - 4, 'ash4'); cv.px(w - 1, h - 4, 'ash2')
    for (x, y) in ((2, h - 1), (w - 3, h - 1), (cx, h - 1)):
        cv.px(x, y, 'char1')
    ct = int(h * 0.42)
    for y in range(ct, h - 3):
        for x in range(cx - 2, cx + 2):
            cv.px(x, y, 'silroot5' if x == cx - 2 else ('silroot4' if x < cx + 1 else 'silroot2'))
    for y in range(ct + 2, ct + 7):
        cv.px(cx + 2, y, 'silroot4')                                # a run of wax
    cv.px(cx + 2, ct + 7, 'silroot3')
    fh = max(2, int(round(6 * ht)))
    for k in range(fh):
        t = k / fh
        x = cx + int(round(lean * t * t))
        cv.px(x, ct - 1 - k, 'lamp5' if t < 0.45 else ('lamp4' if t < 0.8 else 'lamp3'))
        if t < 0.3:
            cv.px(x - 1, ct - 1 - k, 'lamp3')
    cv.px(cx, ct - 1, 'char0')
    return cv


def grindstone(w=64, h=60):
    """A treadle grindstone: a sandstone wheel worn hollow at its face, on an axle in a frame of
    pegged ash, the crank, the treadle board below, the water trough under the wheel."""
    cv = Canvas(w, h)
    for (x0, x1) in ((8, 6), (w - 12, w - 10)):                     # splayed legs
        for y in range(18, h):
            t = (y - 18) / (h - 18)
            x = int(x0 + (x1 - x0 - 4) * t)
            cv.px(x, y, 'ashsoil4'); cv.px(x + 1, y, 'ashsoil3'); cv.px(x + 2, y, 'ashsoil1')
    for y in range(26, 30):
        for x in range(6, w - 6):
            cv.px(x, y, 'ashsoil5' if y == 26 else ('ashsoil3' if y < 29 else 'ashsoil1'))
    for y in range(32, 40):                                         # the trough
        for x in range(14, w - 14):
            c = 'ashsoil4' if y == 32 else ('ashsoil2' if y < 39 else 'ashsoil1')
            if y == 33 and 16 < x < w - 16:
                c = 'stone2'
            cv.px(x, y, c)
    cx, cy, R = w / 2, 18, 17
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d > R:
                continue
            u, v = (x + 0.5 - cx) / R, (y + 0.5 - cy) / R
            lam = 0.6 - 0.35 * u - 0.35 * v
            c = _pick(STONE, max(0, min(1, lam)))
            if abs(d - R * 0.7) < 0.5 or abs(d - R * 0.4) < 0.5:
                c = _pick(STONE, max(0, lam - 0.25))                # wear rings
            if d > R - 1.2:
                c = 'stone4' if (u + v) < -0.3 else 'stone1'
            cv.px(x, y, c)
    for (dx, dy, c) in ((0, 0, 'ash4'), (1, 0, 'ash2'), (0, 1, 'ash3'), (1, 1, 'ash1')):
        cv.px(int(cx) + dx, int(cy) + dy, c)                        # the axle
    for k in range(9):                                              # the crank
        cv.px(int(cx) + 2 + k, int(cy) + 1 + k // 3, 'ash3')
    for y in range(int(cy) + 4, h - 6):                             # the pitman rod to the treadle
        cv.px(int(cx) + 10, y, 'ashsoil4'); cv.px(int(cx) + 11, y, 'ashsoil2')
    for x in range(10, w - 8):                                      # the treadle
        y = h - 5 + int((x - 10) * 0.08)
        cv.px(x, y, 'ashsoil5'); cv.px(x, y + 1, 'ashsoil3'); cv.px(x, y + 2, 'ashsoil1')
    return cv


def sawhorse_log(w=96, h=50):
    """A sawhorse of split poles lashed in an X at each end, a log lying across it half sawn through,
    the kerf dark, sawdust heaped beneath and caught on the bark."""
    cv = Canvas(w, h)
    for xc in (16, w - 18):                                         # the X legs
        rod(cv, xc - 10, h - 1, xc + 8, 8, 1.8, WOOD, grain=5, seed=xc)
        rod(cv, xc + 10, h - 1, xc - 8, 8, 1.8, DWOOD, grain=5, seed=xc + 1)
        for k in range(4):
            cv.px(xc - 1 + k % 2, 16 + k, 'paper2' if k % 2 else 'paper1')   # the lashing
    rod(cv, 4, 20, w - 4, 20, 2.2, WOOD, grain=6, seed=5)           # the rail
    L0, L1 = 2, w - 2
    lr = 8
    for x in range(L0, L1):                                         # the log
        for y in range(0, 2 * lr):
            v = (y - lr + 0.5) / lr
            if abs(v) > 1:
                continue
            c = 'ash5' if v < -0.55 else ('ash4' if v < 0 else ('ash3' if v < 0.6 else 'ash2'))
            if K.hsh(y, (x + y * 3) // 7, 11) < 0.22 and abs(v) < 0.9:
                c = 'ash1' if v > -0.4 else 'ash3'                  # long fissures in the bark
            elif K.hsh(y, (x + 2) // 5, 12) < 0.08 and v < 0:
                c = 'ash6'                                          # ridges catching the light
            cv.px(x, y + 2, c)
    import ash_props as PR
    PR.end_grain(cv, L0 + 2, lr + 2, 3, lr, 'ash')
    PR.end_grain(cv, L1 - 3, lr + 2, 3, lr, 'ash')
    kx = int(w * 0.58)
    for y in range(2, 2 + int(lr * 1.3)):                           # the kerf, more than half through
        cv.px(kx, y, 'char0'); cv.px(kx + 1, y, 'paper2' if y > 3 else 'char0')
    for x in range(kx - 9, kx + 12):                                # sawdust heap below and on the bark
        t = abs(x - kx - 1) / 10
        for y in range(h - 1 - int(4 * (1 - t)), h):
            cv.px(x, y, 'paper3' if y == h - 1 - int(4 * (1 - t)) else 'paper2')
    for x in range(kx - 3, kx + 5):
        cv.px(x, 2, 'paper3')
    return cv


def split_firewood(w=48, h=34, seed=4):
    import ash_hut_exterior as EX
    import ash_house as AH
    fr, _ = EX.firewood_stack(AH, w=w, h=h, seed=seed)
    return fr


def chopping_block(w=44, h=40):
    """A big round of ash stood as a chopping block, its top cut criss-crossed by the axe, the hatchet
    sunk in it, chips around."""
    cv = Canvas(w, h + 22)
    import ash_props as PR
    top = 22
    for y in range(top + 5, top + h):
        for x in range(2, w - 2):
            u = (x - w / 2) / (w / 2 - 2)
            c = 'ash5' if u < -0.6 else ('ash4' if u < 0 else ('ash3' if u < 0.6 else 'ash2'))
            if K.hsh(x, (y + x * 2) // 6, 13) < 0.24 and abs(u) < 0.92:
                c = 'ash1' if u > -0.5 else 'ash3'                  # bark fissures running up the round
            cv.px(x, y, c)
    PR.end_grain(cv, w / 2, top + 5, w / 2 - 2, 5, 'ash', crack=True)
    for k in range(6):                                              # axe cuts across the top
        x = 8 + k * 5
        cv.px(x, top + 3 + k % 3, 'ashsoil2'); cv.px(x + 1, top + 4 + k % 3, 'ashsoil2')
    ax = Canvas(30, 26)
    for x in range(4, 28):                                          # the hatchet: haft rising out of the cut
        rod(ax, 4, 24, 26, 4, 1.6, WOOD, grain=5, seed=2)
    hd = Canvas(12, 12)
    for y in range(12):
        for x in range(10 - y // 2, 12):
            hd.px(x - 2, y, 'ash5' if y < 3 else ('ash4' if y < 8 else 'ash3'))
    cv.blit(ax, int(w / 2) - 4, top - 18)
    cv.blit(hd, int(w / 2) - 8, top - 4)
    for (x, y) in ((1, top + h - 2), (w - 4, top + h - 1), (w - 8, top + h - 3)):
        cv.px(x, y, 'paper3'); cv.px(x + 1, y, 'paper2')            # chips
    return cv


def hanging_herbs(h=40, kind='silence', seed=0):
    """A bunch of herbs or roots hung head-down from a twine loop: tied tight at the top, fanning out,
    each stem or root drawn, a few leaves curled."""
    rng = random.Random(seed)
    w = 20
    cv = Canvas(w, h)
    ramp = {'silence': ['silroot1', 'silroot2', 'silroot3', 'silroot4', 'silroot5'],
            'berry': ['ash2', 'ash3', 'ash4', 'ash5', 'ash6']}[kind]
    for i in range(9):
        ang = (i - 4) * 0.09 + rng.uniform(-0.03, 0.03)
        L = h - 8 - rng.randint(0, 8)
        for k in range(L):
            x = w / 2 + math.sin(ang) * k * 1.4 + (0.6 * math.sin(k * 0.4 + i) if kind == 'silence' else 0)
            y = 6 + k
            c = ramp[2 + (i % 3 == 0) - (i % 4 == 0)]
            cv.px(int(x), int(y), c)
            if kind == 'silence' and k > L - 6:
                cv.px(int(x) + (i % 2), int(y), ramp[4])            # the pale root tips
        if kind == 'berry':
            for k in range(L // 3, L, 4):
                x = int(w / 2 + math.sin(ang) * k * 1.4)
                for (dx, dy, c) in ((0, 0, 'mistberry3'), (1, 0, 'mistberry2'), (0, 1, 'mistberry1'), (-1, 1, 'mistberry4')):
                    cv.px(x + dx, 6 + k + dy, c)
    for y in range(3, 7):                                           # the tie
        for x in range(int(w / 2) - 2, int(w / 2) + 3):
            cv.px(x, y, 'paper3' if y == 4 else 'paper1')
    cv.px(w // 2, 0, 'paper2'); cv.px(w // 2, 1, 'paper1'); cv.px(w // 2 - 1, 2, 'paper2')
    return cv


# ---------------------------------------------------------------- physical motion (ash_phys)
def _chain_and(spr, chain):
    """A forged chain of `chain` px above a sprite, its top the pivot."""
    cv = Canvas(spr.w, spr.h + chain)
    cx = spr.w // 2
    for y in range(chain):
        if y % 3 == 2:
            cv.px(cx - 1, y, 'ash3'); cv.px(cx + 1, y, 'ash1')
        else:
            cv.px(cx, y, 'ash4' if y % 3 == 0 else 'ash2')
    cv.blit(spr, 0, chain)
    return cv


def lantern_set(seed=0, chain=12, n=24, fps=12, strength=3.0, h=34):
    """An oil lantern on its chain: (loop, react). The loop: a damped pendulum stirred by draughts, the
    flame a spring kicked at random (turbulent lean and height), leaning against the swing. The react
    (a click): pushed, it gives, swings out and settles; the flame flares and lies over with it."""
    import ash_phys as P
    L = chain + h * 0.7
    th = P.pendulum(n, fps, L, seed, strength)
    kick = P.pendulum_kick(n, fps, L, amp=0.24)
    lean = P.spring_noise(n, fps, freq=3.2, zeta=0.3, kicks=9, seed=seed + 5, amp=1.2)
    ht = P.spring_noise(n, fps, freq=4.6, zeta=0.35, kicks=11, seed=seed + 9, amp=0.22)

    pad = P.swing_pad(chain + h, max(np.abs(th).max(), np.abs(kick).max()))

    def fr(f, theta, om):
        flame = (lean[f] - om * 7.0, 1.0 + ht[f] + min(0.25, abs(om) * 2.0))
        return P.swing_render(_chain_and(oil_lantern(h, flame=flame), chain), float(theta), pad=pad)
    idle = [fr(f, th[f], th[f] - th[f - 1]) for f in range(n)]
    react = [fr(f, kick[f], kick[f] - kick[f - 1] if f else 0.0) for f in range(n)]
    return idle, react


def candle_frames(n=24, fps=12, seed=0, h=22):
    """The candle: its flame a damped spring driven by random draughts (lean) and a stiffer one for its
    height - a gutter now and then, never a steady sine."""
    import ash_phys as P
    lean = P.spring_noise(n, fps, freq=2.6, zeta=0.28, kicks=8, seed=seed + 1, amp=1.6)
    ht = P.spring_noise(n, fps, freq=5.0, zeta=0.4, kicks=12, seed=seed + 2, amp=0.28)
    return [candle_holder(h, flame=(float(lean[f]), 1.0 + float(ht[f]))) for f in range(n)]


def hang_set(spr, seed=0, n=24, fps=12, strength=2.5, amp=0.2, length=None):
    """A hanging thing as (loop, react): a damped pendulum in the room's draughts, and the push-swing-
    settle of a click."""
    import ash_phys as P
    pad = P.swing_pad(spr.h, amp)
    return (P.swing_frames(spr, n, fps, length, seed, strength, pad=pad, cap=amp * 0.6),
            P.swing_react(spr, n, fps, length, amp, pad=pad))


def hop_set(spr, height=3.0):
    """A standing thing as (rest frame, react): touched, it squashes, hops under gravity, lands with a
    squash and settles."""
    import ash_phys as P
    return P.hop_set(spr, n=14, fps=14, height=height)


def fire_lean(frames, fps=10, seed=0, amp=2.5, cut=0.62):
    """The hearth fire's flames lean in the draught: a spring kicked at random leans every row above the
    log bed (cut, of the height) by lean * (how high it is)^1.6. frames: arrays (h, w, 4)."""
    import ash_phys as P
    n = len(frames)
    lean = P.spring_noise(n, fps, freq=1.8, zeta=0.3, kicks=6, seed=seed, amp=amp)
    out = []
    for f, a in enumerate(frames):
        h = a.shape[0]
        b = np.zeros_like(a)
        yc = int(h * cut)
        b[yc:] = a[yc:]
        for y in range(yc):
            dx = int(round(lean[f] * ((yc - y) / yc) ** 1.6))
            b[y] = np.roll(a[y], dx, axis=0)
            if dx > 0:
                b[y, :dx] = 0
            elif dx < 0:
                b[y, dx:] = 0
        out.append(b)
    return out


def spark_frames(w, h, sx0, sx1, sy, n=24, fps=12, seed=0):
    """Sparks off the fire as particles: thrown up hot (lamp5), slowed by drag and pulled back by gravity
    as they cool (lamp4, lamp2), gone before the arch."""
    import ash_phys as P

    def spawn(r):
        return (r.uniform(sx0, sx1), sy + r.uniform(-2, 2), r.uniform(-16, 16), r.uniform(-75, -45))
    parts = P.particles(n, fps, rate=5.0, life=0.75, spawn=spawn, accel=(0.0, 30.0), drag=2.6, turb=18.0, seed=seed)
    out = []
    for f in range(n):
        cv = Canvas(w, h)
        for (x, y, age, k) in parts[f]:
            c = 'lamp5' if age < 0.35 else ('lamp4' if age < 0.65 else 'lamp2')
            cv.px(int(x), int(y), c)
        out.append(cv)
    return out


def carved_charm(h=28, seed=0):
    """A spirit charm whittled from dark heartwood: a hooded little figure, knife facets catching the
    light, two hollow eyes, violet spirit marks inlaid down its front, hung on a plaited cord."""
    w = int(h * 0.62)
    cv = Canvas(w, h)
    cx = w / 2
    top = 5
    for y in range(top, h):
        t = (y - top) / (h - top)
        hw = (w / 2 - 1) * (0.62 + 0.38 * math.sin(math.pi * min(1.0, t * 1.6 + 0.1)))
        if t > 0.86:
            hw *= 1 - (t - 0.86) * 2.2
        for x in range(int(cx - hw), int(math.ceil(cx + hw))):
            u = (x + 0.5 - cx) / max(1.0, hw)
            f = ((x + 2 * y) // 3) % 3                              # knife facets
            b = 0.66 - 0.42 * u - 0.22 * t - (0.16 if f == 0 else 0)
            cv.px(x, y, _pick(['char1', 'wood1', 'wood2', 'wood3', 'wood4', 'wood5'], max(0, min(1, b))))
    hy = top + int((h - top) * 0.22)
    for (dx, dy) in ((-2, 0), (2, 0)):                              # the hollow eyes
        cv.px(int(cx) + dx - (1 if dx < 0 else 0), hy + dy, 'char0')
        cv.px(int(cx) + dx - (1 if dx < 0 else 0), hy + dy + 1, 'char1')
    for y in range(hy - 4, hy - 1):                                 # the hood's edge
        for x in range(int(cx) - 3, int(cx) + 3):
            if cv.get(x, y)[3] and y == hy - 3:
                cv.px(x, y, 'wood5' if x < cx else 'wood3')
    for k, y in enumerate(range(hy + 5, h - 4, 3)):                 # inlaid spirit marks
        cv.px(int(cx) - 1 + (k % 2), y, 'spirit4'); cv.px(int(cx) - (k % 2), y + 1, 'spirit2')
    for y in range(0, top + 1):                                     # the cord
        cv.px(int(cx) + (y % 2), y, 'paper2' if y % 2 else 'paper1')
    return cv


def burlap_sack(w=48, h=50, fill='root', seed=0):
    """A burlap sack slumped on the boards: a wide soft body, the weave in a fine cross-hatch, creases
    where it sags, the mouth rolled down in a thick lip, the goods heaped over it (silence roots: bone
    white, forked, with hair roots), the cord loose, a rune tag on it."""
    rng = random.Random(seed)
    cv = Canvas(w + 6, h + 4)
    BUR = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'paper0', 'paper1', 'paper2']
    lip = int(h * 0.3)
    folds = [(w * 0.3, 0.55), (w * 0.52, 0.8), (w * 0.7, 0.4)]
    for y in range(lip, h):
        t = (y - lip) / (h - lip)
        hw = w / 2 * (0.5 + 0.5 * math.sqrt(t)) + 0.7 * math.sin(y * 0.7 + seed)   # gathered neck, slumped wide base
        if t > 0.93:
            hw -= (t - 0.93) * 30                                   # the base corners turn under
        cx = w / 2 + 1 + t * 2.0
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x + 0.5 - cx) / hw
            v = (t - 0.55) / 0.5
            b = 0.72 - 0.42 * u - 0.3 * max(0.0, v) - 0.15 * u * u
            if (x + y) % 2 == 0 and (x // 2 + y // 2) % 2:
                b -= 0.12                                           # the weave
            for (fx, fl) in folds:
                if t < fl and abs(x + 0.5 - (fx + t * 3)) < 0.6:
                    b -= 0.28 * (1 - t / fl)                        # folds running down from the lip
                elif t < fl and abs(x + 0.5 - (fx + t * 3) + 1) < 0.6:
                    b += 0.12 * (1 - t / fl)
            if y == h - 1 or abs(u) > 0.95:
                b = min(b, 0.1)
            cv.px(x, y, _pick(BUR, max(0, min(1, b))))
    for y in range(lip - 3, lip + 2):                               # the rolled lip
        for x in range(int(w * 0.22), int(w * 0.82) + 1):
            u = (x - w / 2) / (w / 2)
            c = 'paper2' if y == lip - 3 else ('paper1' if y < lip else 'ashsoil2')
            if u > 0.6:
                c = 'paper0' if y < lip else 'ashsoil1'
            cv.px(x, y, c)
    if fill == 'root':                                              # silence roots heaped over the lip
        for i in range(9):
            x0 = w * 0.25 + i * (w * 0.55) / 8 + rng.uniform(-1, 1)
            L = rng.randint(7, 13)
            ang = rng.uniform(-0.6, 0.6)
            for k in range(L):
                x = x0 + math.sin(ang) * k
                y = lip - 2 - math.cos(ang) * k * 0.8
                cv.px(int(x), int(y), 'silroot4' if k < L - 3 else 'silroot5')
                cv.px(int(x) + 1, int(y), 'silroot2')
                if k == L // 2:
                    cv.px(int(x) - 1, int(y) - 1, 'silroot3')       # a fork
                    cv.px(int(x) - 2, int(y) - 2, 'silroot4')
        for i in range(3):                                          # two spilled on the boards
            x0, y0 = w + 1 - i * 4, h - 2 + (i % 2)
            for k in range(6):
                cv.px(x0 + k // 2 - 2, y0 - (k % 2), 'silroot4' if k < 4 else 'silroot5')
    for k in range(8):                                              # the loose cord and its tag
        cv.px(6 + k, lip + 2 + k // 3, 'paper2' if k % 2 else 'paper1')
    for y in range(lip + 5, lip + 11):
        for x in range(12, 18):
            cv.px(x, y, 'paper3' if (x == 12 or y == lip + 5) else 'paper2')
    cv.px(14, lip + 7, 'char1'); cv.px(15, lip + 8, 'char1'); cv.px(14, lip + 9, 'char1')
    return cv


# ================================================================ quality pass: repaints
SAND = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'paper0', 'paper1', 'paper2']
BIRCH2 = ['ash3', 'ash4', 'ash5', 'ash6', 'ash7', 'ash8']
CHARB = ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']


def _strand(cv, pts, lit_side, ramp_lit, ramp_dark, thick=2, phase=0):
    """A laid rope along pts: two pixels thick, the lay (diagonal twist) as a three-step pattern that
    runs along it, the lit side lighter."""
    for i, (x, y) in enumerate(pts):
        tw = (i // 2 + phase) % 3
        ramp = ramp_lit if lit_side(i) else ramp_dark
        cv.px(int(x), int(y), ramp[tw])
        if thick > 1:
            cv.px(int(x) + 1, int(y), ramp[(tw + 1) % 3 + 0 if (tw + 1) % 3 < len(ramp) else 0])


def rope_coil(h=44, seed=0):
    """A coil of hemp rope hung on a peg: four turns laid side by side round an open ring (the wall shows
    through the middle), each turn its own two-pixel strand with the lay twisting along it and a dark
    line between turns; lit from the upper left; a whipped lashing wrap binds the turns at the top under
    the peg; the two loose ends hang out of the coil, one whipped in leather, one frayed."""
    rng = random.Random(seed)
    w = int(h * 0.72)
    cv = Canvas(w, h)
    Ry = (h - 16) / 2
    cx, cy = w / 2, 6 + Ry
    Rx = w / 2 - 1.5
    n = 3
    yy, xx = np.mgrid[0:h, 0:w]
    ang = np.arctan2(yy + 0.5 - cy, xx + 0.5 - cx)
    d = np.hypot((xx + 0.5 - cx) / Rx, (yy + 0.5 - cy) / Ry)        # 1 at the outside of the coil
    inner = 0.4
    ring = (d <= 1.0) & (d >= inner)
    for y, x in zip(*np.nonzero(ring)):
        q = (1.0 - d[y, x]) / (1.0 - inner) * n                     # which turn, 0 outside .. n inside
        k = min(n - 1, int(q))
        f = q - k
        a = ang[y, x]
        rk = (Rx + Ry) * 0.5 * (1 - (k + 0.5) / n * (1 - inner))
        lam = 0.55 - 0.4 * math.cos(a + 2.3) + 0.2 * (0.5 - abs(f - 0.5))
        tw = int((a * rk + f * 2.2 + k * 1.3) // 1.1) % 3            # the lay: clean diagonal steps
        lam += (0.16, 0.0, -0.26)[tw]
        c = _pick(['paper0', 'paper1', 'paper2', 'paper3', 'paper4'], max(0, min(1, lam)))
        if f < 0.34 and k > 0:
            c = 'ashsoil1'                                          # the line between turns
        cv.px(x, y, c)
    top = int(cy - Ry)
    for y in range(top - 1, top + 6):                               # the lashing wrap
        for x in range(int(cx) - 3, int(cx) + 4):
            t = (x + y * 2) % 4
            c = ('paper4', 'paper3', 'paper2', 'paper1')[t] if x < cx else ('paper2', 'paper1', 'paper1', 'paper0')[t]
            if y in (top - 1, top + 5):
                c = 'ashsoil2'
            cv.px(x, y, c)
    for (dx, dy, c) in ((0, 0, 'wood5'), (1, 0, 'wood4'), (2, 0, 'wood3'), (0, 1, 'wood4'), (1, 1, 'wood3'), (2, 1, 'wood2'),
                        (0, 2, 'wood3'), (1, 2, 'wood2'), (2, 2, 'wood1'), (0, 3, 'wood2'), (1, 3, 'wood1'), (2, 3, 'wood1')):
        cv.px(int(cx) - 1 + dx, top - 5 + dy, c)                    # the peg
    bot = int(cy + Ry)
    for (sx, L, whip) in ((cx - 3, 8, True), (cx + 2, 5, False)):     # the two ends, out of the bottom of the coil
        for j in range(L):
            x = sx + 0.7 * math.sin(j * 0.4 + sx)
            y = bot - 1 + j
            cv.px(int(x), int(y), ('paper3', 'paper2', 'paper1')[(j // 2) % 3])
            cv.px(int(x) + 1, int(y), ('paper2', 'paper1', 'paper0')[(j // 2 + 1) % 3])
        ex, ey = int(sx + 0.7 * math.sin((L - 1) * 0.4 + sx)), bot - 1 + L - 1
        if whip:
            for j in range(3):
                cv.px(ex, ey - j, 'copper2'); cv.px(ex + 1, ey - j, 'copper1')
        else:
            for (dx, dy) in ((-1, 1), (0, 2), (1, 1), (2, 2)):
                cv.px(ex + dx, ey + dy, 'paper3')
    return cv


def tool_roll_closed(w=54):
    """His leather tool roll, rolled and tied, lying on the bench: a fat cylinder of oiled leather lit
    along its top, a stitched edge seam, two thongs wrapped round it and knotted, the rolled end showing
    the spiral of the leather, and out of the other end the handles of his chisels and gouges, each its
    own: a ball-ended one, a long octagonal one, a gouge with a brass ferrule, a stubby mortise chisel."""
    h = 18
    cv = Canvas(w, h)
    x0, x1, cy, R = 13, w - 4, 10.0, 6.5
    for x in range(x0, x1):
        for y in range(int(cy - R), int(cy + R) + 1):
            v = (y + 0.5 - cy) / R
            if abs(v) > 1:
                continue
            b = 0.62 - 0.55 * v
            if K.hsh(x // 3, y, 9) < 0.12:
                b -= 0.12                                           # scuffs in the leather
            if abs(v) > 0.88:
                b = 0.05
            cv.px(x, y, _pick(['char1', 'copper0', 'copper1', 'copper2', 'copper3'], max(0, min(1, b))))
    for x in range(x0 + 1, x1 - 1, 2):
        cv.px(x, int(cy - R * 0.55), 'paper2')                      # the edge seam's stitches
    for xt in (x0 + 9, x1 - 12):                                    # the thongs
        for y in range(int(cy - R) - 1, int(cy + R) + 2):
            v = (y - cy) / R
            cv.px(xt, y, 'ashsoil4' if v < 0 else 'ashsoil2')
            cv.px(xt + 1, y, 'ashsoil3' if v < 0 else 'ashsoil1')
    kx = x1 - 12                                                    # the knot and its tails
    for (dx, dy, c) in ((0, -8, 'ashsoil4'), (1, -8, 'ashsoil3'), (2, -9, 'ashsoil3'), (-1, -9, 'ashsoil2'), (3, -10, 'ashsoil2')):
        cv.px(kx + dx, int(cy) + dy + 1, c)
    for y in range(int(cy - R), int(cy + R) + 1):                   # the rolled end: the leather's spiral
        for x in range(x1 - 1, x1 + 3):
            d = math.hypot((x + 0.5 - x1) / 2.4, (y + 0.5 - cy) / R)
            if d <= 1:
                ring = int(d * 4) % 2
                cv.px(x, y, 'copper2' if ring == 0 and y < cy else ('copper0' if ring else 'copper1'))
    handles = [(cy - 3.5, 9, 2.2, 'ball'), (cy - 0.5, 12, 1.8, 'oct'), (cy + 2.5, 8, 1.9, 'ferrule'), (cy + 4.8, 6, 2.4, 'stub')]
    for (hy, L, r, kind) in handles:                                # the handles out of the open end
        rod(cv, x0 - L, hy, x0 + 1, hy, r, WOOD if kind != 'oct' else GREYWOOD[1:], grain=3, seed=int(hy * 3))
        if kind == 'ball':
            for (dx, dy) in ((-1, -1), (0, -1), (-1, 0), (0, 0), (-1, 1), (0, 1)):
                cv.px(x0 - L + dx, int(hy) + dy, 'wood5' if dy < 0 else 'wood3')
        if kind == 'ferrule':
            cv.px(x0 - 1, int(hy) - 1, 'gold3'); cv.px(x0 - 1, int(hy), 'gold2'); cv.px(x0 - 1, int(hy) + 1, 'gold1')
    for x in range(x0 - 10, x1 + 2):                                # contact shadow on the bench
        cv.px(x, h - 1, 'char1')
    return cv


def bark_strips2(h=56, n=4, seed=0):
    """Strips of ash bark hung from a lashed stick to dry: the outer bark facing us, grey and fissured
    with flecks of lichen; their edges curling in to show the pale tan inner bark; the bottom ends
    curled up into rolls; each strip its own width, length and curl."""
    rng = random.Random(seed)
    w = n * 9 + 6
    cv = Canvas(w, h)
    rod(cv, 1, 3, w - 2, 3, 1.8, GREYWOOD, grain=4, seed=seed)       # the stick
    for i in range(n):
        x0 = 4 + i * 9 + rng.randint(-1, 1)
        sw = rng.randint(6, 8)
        L = h - 10 - rng.randint(0, 12)
        curl_side = rng.choice((-1, 1))
        for k in range(4):                                          # the twine loop
            cv.px(x0 + sw // 2, 4 + k, 'paper2' if k % 2 else 'paper1')
        for y in range(8, 8 + L):
            t = (y - 8) / L
            wob = int(round(0.8 * math.sin(y * 0.3 + i)))
            for x in range(sw):
                u = x / (sw - 1)
                edge_in = (curl_side < 0 and x == 0) or (curl_side > 0 and x == sw - 1)
                if edge_in:
                    c = 'paper3' if y % 3 else 'paper2'             # the curled edge: the inner bark
                elif (curl_side < 0 and x == 1) or (curl_side > 0 and x == sw - 2):
                    c = 'copper2'
                else:
                    b = 0.7 - 0.5 * u
                    if K.hsh(x, y // 3, i) < 0.28:
                        b -= 0.35                                   # fissures
                    c = _pick(['ash1', 'ash2', 'ash3', 'ash4', 'ash5'], max(0, min(1, b)))
                    if K.hsh(x, y, i + 50) < 0.025:
                        c = 'mist4'                                 # lichen
                cv.px(x0 + x + wob, y, c)
        ry = 8 + L                                                  # the curled-up end
        for x in range(sw):
            cv.px(x0 + x, ry, 'paper2' if x < sw - 2 else 'copper1')
            cv.px(x0 + x, ry + 1, 'paper1' if 0 < x < sw - 1 else 'ash2')
        cv.px(x0 + sw // 2, ry, 'copper0')
    return cv


def log_end(r, kind='round', a0=0.0, seed=0):
    """One stick of firewood seen end on: a full round, or a half split along a diameter (flat face
    toward a0). The bark is a thick dark rind lit on its upper left; the end grain is pale sawn ash
    with darker growth rings round the pith, a radial drying check or two, and the light falling
    across it from the upper left."""
    rng = random.Random(seed)
    n = int(r * 2 + 3)
    cv = Canvas(n, n)
    cx = cy = r + 1.5
    px_, py_ = cx, cy
    nx, ny = math.cos(a0), math.sin(a0)
    if kind == 'half':                                              # the pith sits on the flat face
        cx += -nx * r * 0.35; cy += -ny * r * 0.35
        px_, py_ = cx, cy
    checks = [rng.uniform(-math.pi, math.pi) for _ in range(2 if r > 5 else 1)]
    ring_w = 1.9 if r > 6 else 1.6
    for y in range(n):
        for x in range(n):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            dd = math.hypot(dx, dy)
            if dd > r:
                continue
            if kind == 'half' and dx * nx + dy * ny > 0.4:
                continue
            ang = math.atan2(dy, dx)
            lit = -(dx + dy) / (1.414 * max(dd, 0.5))               # +1 toward the upper left
            if dd > r - (1.3 if r > 6 else 1.0):
                c = ('ashsoil4' if lit > 0.5 else 'ashsoil3') if lit > 0.0 else ('ashsoil2' if lit > -0.6 else 'ashsoil1')
                if K.hsh(int(ang * 6), 0, seed) < 0.3 and lit > -0.3:
                    c = 'ashsoil2'                                  # a furrow in the bark
                cv.px(x, y, c)
                continue
            if kind == 'half' and dx * nx + dy * ny > -0.7:
                c = 'paper3' if (nx + ny) < 0 else 'wood3'          # the split face's edge
                cv.px(x, y, c)
                continue
            if dd > r - (2.0 if r > 6 else 1.6):
                c = 'wood4' if lit > -0.3 else 'wood3'              # the sapwood just under the bark
            else:
                ring = (dd + seed * 0.37) % ring_w
                t = (x + 0.5 - (r + 1.5) + y + 0.5 - (r + 1.5)) / (r * 1.414)
                base = 'paper3' if t < -0.25 else ('wood6' if t < 0.4 else 'wood5')
                c = ('wood5' if t < 0.4 else 'wood4') if ring < 0.45 else base
            for ca in checks:
                da = math.atan2(math.sin(ang - ca), math.cos(ang - ca))
                if 1.2 < dd < r - 1.6 and abs(da) * dd < 0.5:
                    c = 'wood3'                                     # a drying check
            if dd < 0.9:
                c = 'wood2'                                         # the pith
            cv.px(x, y, c)
    return cv


def split_pile(w=54, h=36, seed=0):
    """Firewood stacked end on, packed the way a woodcutter packs it: each row nested in the hollows of
    the one below, every round its own size, bark rind and ring count, a few split halves laid flat
    side down along the top; the back rows a step into shade; a contact shadow under the pile."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    n0 = max(3, int(round((w - 2) / 12.5)))
    r = (w - 2) / (2.0 * n0)
    pieces = []
    ri, yb = 0, h - 1.5
    while True:
        n = n0 - ri
        if n < 1 or yb - 2 * r < 0:
            break
        top = n == 1 or yb - 2 * r - r * 1.72 < 0
        x0 = 1 + r + ri * r
        for j in range(n):
            rr = r * rng.uniform(0.86, 1.0)
            kind = 'round'
            cy = yb - rr if kind == 'round' else yb - rr * 0.35
            pieces.append((ri, x0 + 2 * r * j + rng.uniform(-0.4, 0.4), cy, rr, kind))
        yb -= r * 1.72
        ri += 1
    for (ri, cx, cy, rr, kind) in sorted(pieces, key=lambda p: -p[0]):
        piece = log_end(rr, kind, math.pi / 2, seed=rng.randint(0, 99))
        if ri > 0:
            m = piece.a[..., 3] > 0
            for y_, x_ in zip(*np.nonzero(m)):
                piece.shift(x_, y_, -1)
        o = K.outlined(piece)
        cv.blit(o, int(round(cx - piece.w / 2 - 1)), int(round(cy - piece.h / 2 - 1)))
    for x in range(2, w - 2):
        if cv.get(x, h - 1)[3] == 0:
            cv.px(x, h - 1, 'char1')
    return cv


def adze2(h=42):
    """An adze: a slightly crooked ash haft, the forged socket round its head, and the blade turned
    across it and curving down, dished, its bevel bright at the edge, rust in the hollow."""
    w = 28
    cv = Canvas(w, h)
    rod(cv, 8, h - 2, 6, 18, 2.0, WOOD, grain=4, seed=3)
    rod(cv, 6, 18, 7, 8, 2.0, WOOD, grain=4, seed=4)
    for y in range(2, 11):                                          # the socket
        for x in range(3, 12):
            u = (x - 3) / 8
            c = 'ash5' if u < 0.25 else ('ash4' if u < 0.6 else 'ash2')
            if y == 2:
                c = 'ash6'
            cv.px(x, y, c)
    for x in range(11, w - 1):                                      # the blade, curving down
        t = (x - 11) / (w - 13)
        yc = 4 + 10 * t * t
        th_ = 4.5 - 2 * t
        for y in range(int(yc - th_ / 2), int(yc + th_ / 2) + 1):
            v = (y - (yc - th_ / 2)) / max(1, th_)
            c = 'ash5' if v < 0.25 else ('ash3' if v < 0.7 else 'ash2')
            cv.px(x, y, c)
    for k in range(4):
        cv.px(w - 2, int(4 + 10) - 2 + k, 'ash7' if k < 2 else 'ash6')  # the honed edge
    rust(cv, 13, 5, 9, 6, 3, seed=7)
    return cv


def bow_saw(w=58, h=32):
    """A bow saw hung on a nail: two shaped ash arms (thick at the stretcher, tapering to the ends), the
    stretcher between them, the blade along the bottom with its teeth, and the arms' tops drawn together
    by a thin twisted cord, its toggle stick wound in it and hanging down past the stretcher."""
    cv = Canvas(w, h)
    lx, rx = 5, w - 6
    for (x0, x1, sd) in ((lx + 2, lx, 1), (rx - 2, rx, 2)):
        for y in range(1, h):
            t = y / (h - 1)
            x = x0 + (x1 - x0) * t
            r = 1.0 + 1.0 * math.sin(math.pi * min(1.0, t * 1.1))
            for xx in range(int(x - r), int(x + r) + 1):
                u = (xx + 0.5 - x) / max(0.6, r)
                if abs(u) <= 1:
                    cv.px(xx, y, 'wood5' if u < -0.3 else ('wood4' if u < 0.4 else 'wood2'))
    rod(cv, lx + 2, h * 0.5, rx - 2, h * 0.5, 1.4, WOOD, grain=5, seed=3)
    for x in range(lx + 3, rx - 2):                                 # the twisted cord: two thin strands
        s_ = (x // 2) % 2
        cv.px(x, 2 + s_, 'paper3'); cv.px(x, 3 - s_, 'paper1')
    tx = w // 2 + 6                                                 # the toggle, wound in, hanging past
    for k in range(int(h * 0.5) + 3):
        x = tx + k * 0.25
        cv.px(int(x), 3 + k, 'wood4'); cv.px(int(x) + 1, 3 + k, 'wood2')
    by = h - 7
    for x in range(lx + 2, rx - 1):                                 # the blade and its teeth
        cv.px(x, by, 'ash6'); cv.px(x, by + 1, 'ash4'); cv.px(x, by + 2, 'ash3')
        if x % 2 == 0:
            cv.px(x, by + 3, 'ash2')
    rust(cv, lx + 4, by, rx - lx - 8, 2, 3, seed=5)
    for x in (lx + 1, rx - 1):
        cv.px(x, by + 1, 'gold3')                                   # the pins
    for (x, dx) in ((lx, -1), (rx, 1)):
        for y in range(h - 4, h):
            cv.px(x, y, 'wood2'); cv.px(x + dx, y, 'wood1')         # handle ends, dark from hands
    return cv


def fire_irons(h=58):
    """Fire irons hung on a bar by the hearth: a poker with a hooked point, a shovel with a turned-up
    lip, and tongs with claw ends; each a square bar with a twisted section, a ring to hang it by and a
    brass knob; black iron lit along its left edge, rust near the business ends."""
    w = 34
    cv = Canvas(w, h)
    for x in range(2, w - 2):                                       # the bar on two pins
        cv.px(x, 2, 'ash5'); cv.px(x, 3, 'ash3'); cv.px(x, 4, 'ash1')

    def shank(x, y0, y1):
        for y in range(y0, y1):
            tw = (y // 2) % 2 if 13 < y < 24 else 2
            cv.px(x - 1, y, ('ash5', 'ash4', 'ash4')[tw]); cv.px(x, y, ('ash3', 'ash5', 'ash2')[tw])
            cv.px(x + 1, y, 'char1')
    for xi, kind in ((7, 'poker'), (17, 'shovel'), (27, 'tongs')):
        for k in range(10):                                         # the ring
            a = k / 10 * 2 * math.pi
            cv.px(int(xi + 2.2 * math.sin(a)), int(7 + 2.2 * math.cos(a)), 'ash5' if math.sin(a) < 0 else 'ash2')
        cv.px(xi - 1, 10, 'gold3'); cv.px(xi, 10, 'gold2'); cv.px(xi + 1, 10, 'gold1')    # the knob
        cv.px(xi - 1, 11, 'gold2'); cv.px(xi, 11, 'gold1')
        L = {'poker': h - 18, 'shovel': h - 24, 'tongs': h - 20}[kind]
        if kind != 'tongs':
            shank(xi, 12, 12 + L)
        else:
            shank(xi - 2, 12, 12 + L); shank(xi + 2, 16, 12 + L)
            cv.px(xi, 16, 'ash6'); cv.px(xi - 1, 16, 'ash4'); cv.px(xi + 1, 16, 'ash4')   # the rivet
        ey = 12 + L
        if kind == 'poker':
            for (dx, dy) in ((0, 0), (0, 1), (1, 2), (2, 2), (3, 1), (3, 0), (-1, 0), (-1, 1)):
                cv.px(xi + dx, ey + dy, 'ash4' if dx <= 0 else 'ash2')
            rust(cv, xi - 1, ey - 4, 3, 5, 2, seed=12)
        elif kind == 'shovel':
            for y in range(ey, ey + 10):
                for x in range(xi - 4, xi + 5):
                    u = (x - (xi - 4)) / 8
                    c = 'ash4' if u < 0.3 else ('ash3' if u < 0.75 else 'ash2')
                    if y == ey + 9 or x in (xi - 4, xi + 4):
                        c = 'ash5' if x < xi else 'ash3'            # the turned-up lip
                    cv.px(x, y, c)
            rust(cv, xi - 3, ey + 3, 7, 5, 3, seed=11)
        else:
            for k in range(5):
                cv.px(xi - 2 - k // 2, ey + k, 'ash4'); cv.px(xi - 1 - k // 2, ey + k, 'ash2')
                cv.px(xi + 2 + k // 2, ey + k, 'ash3'); cv.px(xi + 3 + k // 2, ey + k, 'char1')
    return cv


def contact(cv, x0, x1, y, c='char1'):
    """A one-pixel contact shadow along the bottom row, only where nothing is painted."""
    for x in range(max(0, x0), min(cv.w, x1)):
        if cv.get(x, y)[3] == 0:
            cv.px(x, y, c)


def sap_pail2(w=24, h=24, seed=0):
    """A birch-bark sap pail: the bark wrapped round and laced up one seam with split spruce root; white
    and silvery, its lenticels as short dark horizontal dashes that bend round the curve, a strip
    peeling back to show the warm inner bark; a bent-wood rim hoop with its own grain; the amber sap
    inside with a glint; a wire bail hooked through two ears; a contact shadow under the base."""
    rng = random.Random(seed)
    top = 8
    H = top + h + 2
    cv = Canvas(w, H)
    cx = w / 2
    ry = 2.5
    for y in range(top, top + h):                                   # the body, a little narrower at the foot
        t = (y - top) / (h - 1)
        hw = w / 2 - 0.5 - 1.6 * t
        bot = top + h - 1 - ry * math.sqrt(max(0, 1 - 0))           # the base ellipse is drawn below
        for x in range(int(cx - hw), int(math.ceil(cx + hw))):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1:
                continue
            b = 0.8 - 0.62 * u - 0.12 * u * u
            if K.hsh(x // 2, y // 3, seed + 7) < 0.15:
                b -= 0.15                                           # the bark's silvery mottling
            c = _pick(BIRCH2, max(0, min(1, b)))
            cv.px(x, y, c)
    for y in range(top + h - 1, top + h + 1):                       # the base, an ellipse's lower half
        hw = w / 2 - 2.1
        for x in range(int(cx - hw), int(math.ceil(cx + hw))):
            u = (x + 0.5 - cx) / hw
            yy = top + h - 1 + ry * 0.7 * math.sqrt(max(0, 1 - u * u))
            if y <= yy:
                cv.px(x, y, 'ash3' if u > -0.3 else 'ash4')
    for i in range(int(h * w / 22)):                                # lenticels: dashes bent round the body
        y = rng.randint(top + 3, top + h - 3)
        hw = w / 2 - 0.5 - 1.6 * (y - top) / (h - 1)
        u = rng.uniform(-0.85, 0.8)
        L = max(1, int(round(3.2 * math.sqrt(1 - u * u))))
        x = int(cx + u * hw)
        cc = 'ash2' if u < 0.2 else 'char2'
        for k in range(L):
            if cv.get(x + k, y)[3]:
                cv.px(x + k, y, cc)
    sx = int(cx + 0.45 * (w / 2))                                   # the laced seam
    for y in range(top + 3, top + h - 1):
        cv.px(sx, y, 'ash3')
        if (y - top) % 3 == 0:
            cv.px(sx - 1, y, 'wood4'); cv.px(sx + 1, y, 'wood3'); cv.px(sx, y, 'wood5')
    px0, py0 = int(cx - w * 0.28), top + h // 2 - 1                 # a strip of bark peeling back
    for (dx, dy, c) in ((0, 0, 'copper2'), (1, 0, 'copper3'), (2, 0, 'copper2'), (0, 1, 'copper1'), (1, 1, 'copper2'),
                        (2, 1, 'copper2'), (3, 1, 'copper1'), (1, 2, 'copper1'), (2, 2, 'copper1'),
                        (3, -1, 'ash8'), (4, -1, 'ash7'), (4, 0, 'ash6'), (5, 0, 'ash4')):
        cv.px(px0 + dx, py0 + dy, c)
    for x in range(0, w):                                           # the bent-wood rim hoop: two rows round the top
        u = (x + 0.5 - cx) / (w / 2)
        if abs(u) > 1:
            continue
        yb = top + ry * math.sqrt(max(0, 1 - u * u))                # its front edge
        b = 0.75 - 0.55 * u
        for dy in range(3):
            c = _pick(WOOD[1:], max(0, min(1, b - dy * 0.22)))
            if K.hsh(x // 3, dy, seed) < 0.25 and dy == 1:
                c = 'wood3'                                         # grain in the hoop
            cv.px(x, int(yb) - 1 + dy, c)
        yt = top - ry * math.sqrt(max(0, 1 - u * u))                # its back edge
        cv.px(x, int(yt), 'wood4' if u < 0.3 else 'wood3')
    for y in range(int(top - ry) + 1, top + 2):                     # the sap, inside the rim
        for x in range(1, w - 1):
            u = (x + 0.5 - cx) / (w / 2 - 1.5)
            if abs(u) >= 1:
                continue
            e = ry * math.sqrt(1 - u * u)
            if top - e + 1 <= y <= top + e - 1:
                c = 'lamp2' if y > top - e + 2 else 'lamp1'         # the far rim shades the sap
                if u > 0.4:
                    c = 'lamp1'
                cv.px(x, y, c)
    gx = int(cx - w * 0.2)
    cv.px(gx, top, 'lamp4'); cv.px(gx + 1, top, 'lamp3'); cv.px(gx + 2, top, 'lamp3')   # the glint
    for (ex, c) in ((0, 'ash3'), (w - 1, 'ash2')):                 # the ears and the wire bail
        cv.px(ex, top + 1, c); cv.px(ex, top + 2, 'char2')
    for i in range(60):
        a = i / 59 * math.pi
        x = cx - (w / 2 - 0.5) * math.cos(a)
        y = top + 1 - (top + 0.5) * math.sin(a) * 0.95
        cv.px(int(x), int(y), 'ash6' if a < 1.2 else ('ash4' if a < 2.2 else 'ash3'))
    contact(cv, 1, w - 1, H - 1)
    return cv


def folded_blankets2(w=40, kind='trade', layers=2, seed=0):
    """Folded wool blankets stacked on a shelf, seen a little from above: each a soft block with its top
    face catching the light, its front rounded where the cloth is folded over (a single fold crease
    across it, the corners rolled, not cut), the layered cut edges showing at the right end, a fuzz of
    loose wool along the edges. 'trade': a cream point blanket with violet, amber and black bands on a
    grey herringbone one; 'grey': greys only, one with a violet stripe; a fringe hangs from the bottom."""
    lay_h = 9
    h = layers * lay_h + 4
    cv = Canvas(w, h)
    CREAM = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
    GREY = ['ash1', 'ash2', 'ash3', 'ash4', 'ash5']
    GREY2 = ['char1', 'ash1', 'ash2', 'ash3', 'ash4']
    if kind == 'trade':
        specs = [(GREY, 'herring', None), (CREAM, 'plain', {1: 'spirit3', 2: 'spirit2', 5: 'lamp2', 8: 'char1', 9: 'char1'}),
                 (GREY2, 'herring', None)]
    else:
        specs = [(GREY2, 'herring', None), (GREY, 'plain', {3: 'mistberry3', 4: 'mistberry2'}), (GREY2, 'herring', None)]
    specs = specs[:layers]
    rng = random.Random(seed)
    for li, (ramp, weave, bands) in enumerate(specs):
        y0 = h - 3 - (li + 1) * lay_h + 1
        x0 = 1 + li + rng.randint(0, 2)
        x1 = w - 1 - rng.randint(0, 2) - li
        crease = y0 + 5
        for y in range(y0, y0 + lay_h):
            for x in range(x0, x1):
                lx, rx = x - x0, x1 - 1 - x
                ly = y - y0
                # rounded corners: the cloth turns round them
                if (lx + ly < 2) or (lx + (lay_h - 1 - ly) < 2) or (rx + ly < 1) or (rx + (lay_h - 1 - ly) < 1):
                    continue
                if ly < 2:
                    sh = 4 if ly == 0 and lx > 2 else 3             # the top face
                elif y == crease:
                    sh = 1                                          # the fold crease
                elif y == crease + 1:
                    sh = 3
                elif ly == lay_h - 1:
                    sh = 0
                else:
                    sh = 2
                if lx < 2 and 1 < ly < lay_h - 1:
                    sh = min(4, sh + 1)                             # the rolled left end, lit
                if rx < 2 and ly >= 2:
                    sh = 1 if (ly % 2 == 0) else 2                  # the layered cut edges at the right end
                    if rx == 0:
                        sh = max(0, sh - 1)
                if weave == 'herring' and 1 < sh < 4 and ly >= 2:
                    ph = (x // 3) % 2
                    if ((x + y) if ph else (x - y)) % 6 == 0:
                        sh -= 1
                elif weave == 'plain' and ly >= 2 and 1 < sh < 4 and K.hsh(x, y, seed + li) < 0.08:
                    sh -= 1
                c = ramp[max(0, min(4, sh))]
                if bands:
                    bx = (x - x0 - 3) % 12
                    if bx in bands and 1 < lx and rx > 1:
                        bc = bands[bx]
                        dark = {'spirit3': 'spirit2', 'spirit2': 'spirit1', 'lamp2': 'lamp1', 'char1': 'char0',
                                'mistberry3': 'mistberry2', 'mistberry2': 'mistberry1'}
                        c = bc if sh >= 2 else dark[bc]
                        if sh >= 4:
                            c = {'spirit3': 'spirit4', 'spirit2': 'spirit3', 'lamp2': 'lamp3', 'char1': 'char2',
                                 'mistberry3': 'mistberry4', 'mistberry2': 'mistberry3'}[bc]
                cv.px(x, y, c)
        for x in range(x0 + 2, x1 - 1):                             # wool fuzz along the top edge
            if K.hsh(x, li, seed + 3) < 0.2:
                cv.px(x, y0 - 1, ramp[3])
        for y in range(y0 + 2, y0 + lay_h - 1):                     # loose fibres at the cut edge
            if K.hsh(y, li, seed + 9) < 0.35:
                cv.px(x1, y, ramp[1])
    yb = h - 3
    for x in range(w - 17, w - 6):                                  # the fringe of the bottom blanket, a corner hanging
        if x % 2 == 1:
            L = 2 + int(K.hsh(x, 0, seed) * 2)
            for k in range(L):
                cv.px(x, yb + k, specs[0][0][2] if k == 0 else specs[0][0][1])
    return cv


def coat2(h=86, seed=0):
    """A red and black buffalo-check mackinaw hung by its loop from a peg: the collar standing round the
    neck with the dark lining showing in the V; the shoulders sloping steeply down from the peg; both
    sleeves hanging free at the sides, a dark gap between sleeve and body; the cloth draping in folds
    from the peg; horn buttons down the overlapping front; two flap pockets; a grey patch at one elbow;
    turned-back cuffs; the hem a little frayed. Lit from the upper left."""
    w = 50
    cv = Canvas(w, h)
    cx = w / 2
    RED = ['scarlet0', 'scarlet0', 'scarlet1', 'scarlet2', 'scarlet3']
    BLK = ['char0', 'char0', 'char1', 'char2', 'ash1']

    RED = ['char0', 'scarlet0', 'scarlet1', 'scarlet2', 'scarlet3']

    def cloth(x, y, sh, ph=0):
        bx, by = ((x + ph) // 4) % 2, ((y + ph) // 4) % 2
        if bx and by:
            ramp, base = BLK, 1
        elif bx or by:
            ramp, base = RED, 1                                     # where one black band crosses: dark red
        else:
            ramp, base = RED, 3
        return ramp[max(0, min(4, base + sh))]

    neck = 8
    sh_y = 21                                                       # where the shoulders end and the sleeves start
    hem = h - 2

    def body_hw(y):
        if y < sh_y:
            return 3.5 + (y - neck) * 0.95
        return 13.5 + (y - sh_y) * 0.07

    # the body
    for y in range(neck, hem + 1):
        hw = body_hw(y)
        for x in range(int(cx - hw), int(math.ceil(cx + hw))):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1:
                continue
            sh = 1 if u < -0.45 else (-1 if u > 0.5 else 0)
            fold = math.cos((x + 0.5 - cx) / (1 + (y - neck) * 0.035) * 1.25)
            if fold < -0.75 and y > sh_y - 4:
                sh -= 1                                             # folds falling from the peg
            elif fold > 0.85 and y > sh_y:
                sh += 1
            if y < sh_y and abs(abs(u) - 1) < 0.12:
                sh -= 1                                             # the shoulder's edge, turning away
            if y == hem and K.hsh(x, 0, seed) < 0.35:
                continue                                            # the frayed hem
            if y >= hem - 1:
                sh -= 1
            cv.px(x, y, cloth(x, y, sh))
    # the V of the open collar, the dark lining inside
    for y in range(neck, sh_y + 3):
        hv = max(0.0, (sh_y + 3 - y) * 0.32)
        for x in range(int(cx - hv), int(math.ceil(cx + hv))):
            cv.px(x, y, 'char0' if abs(x + 0.5 - cx) < hv - 1 else 'char1')
        for side in (-1, 1):                                        # the collar's turned edge either side of the V
            xe = int(cx + side * (hv + 0.5)) - (1 if side < 0 else 0)
            for k in range(3):
                xx = xe + side * k
                cv.px(xx, y, cloth(xx, y, 2 if side < 0 and k < 2 else (1 if k == 0 else 0), 2))
            cv.px(xe + side * 3, y, 'char0')
    for y in range(neck - 2, neck + 1):                             # the collar standing round the back of the neck
        for x in range(int(cx - 5), int(cx + 5)):
            cv.px(x, y, cloth(x, y, 1 if x < cx else 0, 2))
    # the overlapping front, with buttons
    for y in range(sh_y + 3, hem):
        cv.px(int(cx), y, 'char0')
        cv.px(int(cx) + 1, y, cloth(int(cx) + 1, y, 1))
    for y in range(sh_y + 7, hem - 6, 11):
        for (dx, dy, c) in ((3, 0, 'paper3'), (4, 0, 'paper2'), (3, 1, 'paper1'), (4, 1, 'paper0')):
            cv.px(int(cx) + dx, y + dy, c)
    # flap pockets
    py = int(h * 0.68)
    for (px0, pw) in ((int(cx) - 12, 8), (int(cx) + 5, 8)):
        for x in range(px0, px0 + pw):
            cv.px(x, py, cloth(x, py, 2, 1)); cv.px(x, py + 1, cloth(x, py + 1, 1, 1))
            cv.px(x, py + 2, cloth(x, py + 2, 1, 1)); cv.px(x, py + 3, 'char0')
        cv.px(px0 + pw // 2, py + 2, 'paper2')                      # the pocket's button
    # the sleeves, hanging free; each with its own check phase and a dark gap against the body
    cuff_y = h - 20
    for side in (-1, 1):
        for y in range(sh_y - 3, cuff_y + 4):
            t = (y - sh_y + 3) / (cuff_y + 4 - sh_y + 3)
            xc = cx + side * (16.5 + t * 2.5)
            hw = 4.6 - 0.6 * t
            if y < sh_y + 1:
                hw *= math.sqrt(max(0.05, (y - sh_y + 4) / 5.0))     # the rounded shoulder cap
            for x in range(int(xc - hw), int(math.ceil(xc + hw))):
                u = (x + 0.5 - xc) / hw
                if abs(u) > 1:
                    continue
                s = 1 if u < -0.35 else (-1 if u > 0.45 else 0)
                if side > 0 and u > 0:
                    s -= 1
                if y >= cuff_y:
                    s = 1 if y == cuff_y else (0 if s >= 0 else -1)  # the turned-back cuff
                c = cloth(x, y, s, 2 if side < 0 else 1)
                if y == cuff_y + 3:
                    c = 'char0'
                cv.px(x, y, c)
            inner = int(xc - side * hw) - (1 if side > 0 else 0)
            if y > sh_y:
                cv.px(inner, y, 'char0')                            # the dark gap between sleeve and body
                cv.px(inner - side, y, 'char0')
                cv.px(inner + side, y, cloth(inner + side, y, 1, 2 if side < 0 else 1))
            if side < 0 and y > sh_y - 2:
                xo = int(xc - hw)
                cv.px(xo, y, cloth(xo, y, 1, 2))                    # the lit outer edge of the left sleeve
        xc = cx + side * 19
        for x in range(int(xc - 2), int(xc + 2)):                   # the open end of the sleeve
            cv.px(x, cuff_y + 4, 'char0')
    # the elbow patch on the left sleeve
    ex, ey = int(cx - 20), int(h * 0.48)
    for y in range(ey, ey + 7):
        for x in range(ex, ex + 5):
            edge = y in (ey, ey + 6) or x in (ex, ex + 4)
            c = ('paper2' if (x + y) % 2 else 'ash2') if edge else ('ash4' if x < ex + 2 else 'ash3')
            cv.px(x, y, c)
    # the hanging loop and the peg
    for y in range(3, neck - 1):
        cv.px(int(cx), y, 'char1'); cv.px(int(cx) - 1, y, 'char2')
    for (dx, dy, c) in ((-2, 0, 'wood5'), (-1, 0, 'wood5'), (0, 0, 'wood4'), (1, 0, 'wood3'),
                        (-2, 1, 'wood4'), (-1, 1, 'wood4'), (0, 1, 'wood3'), (1, 1, 'wood2'),
                        (-1, 2, 'wood2'), (0, 2, 'wood2'), (1, 2, 'wood1')):
        cv.px(int(cx) + dx, 1 + dy, c)
    return cv


def spirit_hoop(h=40, seed=0):
    """A spirit charm: a hoop of bent ash bound round with rawhide, a web of sinew strung across it to a
    carved wooden bead at the middle, and from the bottom three cords hanging with carved beads and
    violet-dyed feathers, each feather a quill with its vane barbed and shaded. Hung on a thong loop."""
    rng = random.Random(seed)
    R = h * 0.2
    w = int(2 * R + 8)
    cv = Canvas(w, h)
    cx, cy = w / 2, 5 + R
    for y in range(int(cy - R - 2), int(cy + R + 3)):
        for x in range(w):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if R - 1.1 <= d <= R + 1.1:
                a = math.atan2(y + 0.5 - cy, x + 0.5 - cx)
                lit = -math.cos(a + math.pi / 4 + math.pi)
                wrap = int((a + math.pi) * R / 2.5) % 3 == 0
                if wrap:
                    c = 'paper3' if lit > 0.2 else ('paper2' if lit > -0.4 else 'paper1')   # rawhide binding
                else:
                    c = 'wood5' if lit > 0.2 else ('wood4' if lit > -0.4 else 'wood3')
                if d > R + 0.5 and lit < 0:
                    c = 'wood2'
                cv.px(x, y, c)
    for k in range(4):                                              # the sinew web
        a = k / 4 * 2 * math.pi + math.pi / 4
        a2 = a + 2 * math.pi * 3 / 8
        x0, y0 = cx + (R - 1.5) * math.cos(a), cy + (R - 1.5) * math.sin(a)
        x1, y1 = cx + 2 * math.cos(a2 * 0 + a), cy + 2 * math.sin(a)
        for i in range(24):
            t = i / 23
            cv.px(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), 'paper2' if k < 2 else 'paper1')
    for k in range(4):                                              # a ring of the web, knotted to each spoke
        a = k / 4 * 2 * math.pi + math.pi / 4
        cv.px(int(cx + R * 0.5 * math.cos(a)), int(cy + R * 0.5 * math.sin(a)), 'paper3')
    for (dx, dy, c) in ((-1, -1, 'wood5'), (0, -1, 'wood4'), (-1, 0, 'wood4'), (0, 0, 'wood3'), (1, 0, 'wood2'), (0, 1, 'wood2'), (-1, 1, 'wood3')):
        cv.px(int(cx) + dx, int(cy) + dy, c)                        # the carved bead at the middle
    for y in range(0, int(cy - R)):                                 # the thong loop
        cv.px(int(cx), y, 'copper2' if y % 2 else 'copper1')
    for (k, ox) in enumerate((-R * 0.6, 0, R * 0.6)):               # the three cords with beads and feathers
        x = int(cx + ox)
        y0 = int(cy + math.sqrt(max(0, R * R - ox * ox))) + 1
        L = 2 + (3 if k == 1 else 0)
        for y in range(y0, y0 + L):
            cv.px(x, y, 'copper2')
        by = y0 + L
        for (dx, dy, c) in ((0, 0, 'mistberry3'), (1, 0, 'mistberry2'), (0, 1, 'mistberry2'), (1, 1, 'mistberry1')):
            cv.px(x + dx - (1 if k == 0 else 0), by + dy, c)      # a bead
        fy = by + 2
        FL = h - fy - 1 - (4 if k != 1 else 0)
        for j in range(FL):                                         # the feather: a quill and its vane
            t = j / max(1, FL - 1)
            qx = x + int(round((0.8 if k == 2 else -0.8 if k == 0 else 0.3) * t * 3))
            half = 1.6 * math.sin(math.pi * min(1, 0.12 + t * 0.9)) + 0.2
            for dx in range(-int(half + 0.5), int(half + 0.5) + 1):
                xx = qx + dx
                if dx == 0:
                    c = 'paper3' if t < 0.9 else 'spirit4'          # the quill
                else:
                    barb = (j + abs(dx)) % 3 == 0
                    c = ('spirit4' if dx < 0 else 'spirit3') if not barb else ('spirit3' if dx < 0 else 'spirit2')
                    if abs(dx) > half - 0.5:
                        c = 'spirit2' if dx < 0 else 'spirit1'
                    if t > 0.75 and abs(dx) > 0 and K.hsh(xx, j, seed + k) < 0.3:
                        continue                                    # the ragged tip
                cv.px(xx, fy + j, c)
    return cv


def bark_sheet(cv, x0, y0, L, th, kind, seed=0):
    """One sheet of bark lying flat: its outer face fissured along its length, the two ends curled up
    into C-rolls that show the inner bark, lit along its top."""
    OUT = {'ash': ['ash1', 'ash2', 'ash3', 'ash4', 'ash5'], 'char': ['char0', 'char1', 'char2', 'ash1', 'ash2'],
           'heart': ['spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4']}[kind]
    INN = {'ash': ['copper1', 'copper2', 'copper3'], 'char': ['copper0', 'lamp1', 'lamp2'],
           'heart': ['copper1', 'wood5', 'wood6']}[kind]
    for x in range(L):
        for y in range(th):
            v = y / max(1, th - 1)
            b = 0.85 - 0.75 * v
            if K.hsh(x // 4 + y * 7, y, seed) < 0.3 and 0 < y < th - 1:
                b -= 0.3                                            # a fissure running along the sheet
            if kind == 'char' and K.hsh(x // 2, y, seed + 5) < 0.06:
                cv.px(x0 + x, y0 + y, 'lamp1'); continue            # a glint of the charring's crackle
            cv.px(x0 + x, y0 + y, _pick(OUT, max(0, min(1, b))))
        if x % 9 == 4 and th > 2:
            cv.px(x0 + x, y0, OUT[3])
    for (ex, d) in ((x0, -1), (x0 + L - 1, 1)):                     # the curled ends
        for (dx, dy, k) in ((0, -1, 2), (d, -1, 1), (d, 0, 1), (d, 1, 0), (0, -2, 2), (-d, -2, 1)):
            cv.px(ex + dx, y0 + dy, INN[k])


def bark_bundle2(w=48, h=24, kind='ash', seed=0):
    """A bundle of bark sheets: each sheet its own length and offset, the ends curled to show the inner
    bark, stacked so each casts a dark line on the one below, tied with two wraps of twine knotted on
    top, a tail hanging; contact shadow."""
    rng = random.Random(seed)
    cv = Canvas(w, h + 3)
    n = max(3, (h - 2) // 4)
    th = max(3, (h - 2) // n)
    for i in range(n):
        y0 = h - (i + 1) * th + 1
        off = rng.randint(1, 4)
        L = w - off - rng.randint(1, 4)
        bark_sheet(cv, off, y0, L, th, kind, seed + i * 3)
        for x in range(off, off + L):
            cv.px(x, y0 + th - 1, 'char0' if kind != 'char' else 'char0')
    top = h - n * th
    for tx in (int(w * 0.28), int(w * 0.7)):                        # the twine
        for y in range(top - 1, h + 1):
            if cv.get(tx, y)[3]:
                cv.px(tx, y, 'paper3' if y % 2 else 'paper2'); cv.px(tx + 1, y, 'paper1' if y % 2 else 'paper2')
        for (dx, dy, c) in ((0, top - 1, 'paper4'), (1, top - 1, 'paper2'), (0, top, 'paper2'), (1, top, 'paper1'),
                            (2, top, 'paper2'), (3, top + 1, 'paper1'), (3, top + 2, 'paper2'), (4, top + 3, 'paper1')):
            cv.px(tx + dx, dy, c)                                   # the knot and its tail over the front
    contact(cv, 0, w, h + 2)
    return cv


def plank_stack2(w=76, h=28, seed=0):
    """Sawn ash planks stacked to dry, stickered: layers of boards with thin square sticks between them so
    the air gets through; the boards' front edges lit on top with the grain running along them and a knot
    or two; their right ends cut square showing end grain arcs; the lengths staggered; contact shadow."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    PL = ['wood3', 'wood4', 'wood5', 'wood6', 'paper3']
    bt, st = 5, 2
    nlay = (h - 1) // (bt + st)
    y = h - 1 - bt
    for li in range(nlay):
        xs = rng.randint(0, 4) + (li % 2)
        xe = w - 1 - rng.randint(0, 5)
        nb = 2 if li % 2 == 0 else 3
        if xe - xs < 30 * (nb - 1) + 8:
            nb = 1 if xe - xs < 38 else 2
        cuts = sorted(rng.sample(range(xs + 14, xe - 14), nb - 1)) if nb > 1 else []
        edges = [xs] + cuts + [xe]
        for b in range(nb):
            a, e = edges[b] + (1 if b else 0), edges[b + 1]
            for x in range(a, e):
                for yy in range(bt):
                    if yy == 0:
                        c = PL[4] if x < (a + e) / 2 else PL[3]     # the lit top arris
                    elif yy == bt - 1:
                        c = PL[0]
                    else:
                        c = PL[2]
                        q = yy + 0.6 * math.sin(x * 0.09 + b + li * 2)
                        if abs(q - 2.2) < 0.4:
                            c = PL[1]                               # the grain along the edge
                    cv.px(x, y + yy, c)
            if e - a > 12:                                          # a knot
                kx = rng.randint(a + 4, e - 5)
                cv.px(kx, y + 2, 'wood2'); cv.px(kx + 1, y + 2, 'wood3'); cv.px(kx, y + 1, 'wood6')
            for yy in range(1, bt - 1):                             # the end grain at the board's right end
                cv.px(e - 1, y + yy, 'wood6' if yy == 1 else ('wood4' if yy == 2 else 'wood5'))
            cv.px(e - 2, y + 2, 'wood4')
            cv.px(a, y + 1, 'paper3')
            if b:
                for yy in range(bt):
                    cv.px(a - 1, y + yy, 'char1')                  # the butt joint between boards
        if li < nlay - 1:
            for sx in (xs + 6, (xs + xe) // 2, xe - 8):             # the stickers
                for yy in range(st):
                    cv.px(sx, y - st + yy, 'ashsoil4' if yy == 0 else 'ashsoil2')
                    cv.px(sx + 1, y - st + yy, 'ashsoil3' if yy == 0 else 'ashsoil1')
        y -= bt + st
    contact(cv, 0, w, h - 1)
    return cv


def sawbuck_log(w=96, h=52, seed=0):
    """A sawbuck with a log on it, half sawn: two X frames of ash poles, the legs crossing low and the
    log lying in the V their tops make (each back leg behind the log, each front leg in front of it),
    rope lashing at the crossings and a stretcher between; the log's grey bark streaked along its
    length, its sawn right end a pale disc of growth rings; a dark saw kerf cut half through it with a
    heap of sawdust under it; contact shadow."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    lr = 8.0                                                        # the log's radius
    ly = 14.0                                                       # its centre line
    lx0, lx1 = 4, w - 10
    xs = (24, w - 30)
    cross_y = ly + lr + 6
    feet = h - 2

    def leg(xa, ya, xb, yb, ramp):
        rod(cv, xa, ya, xb, yb, 1.6, ramp, grain=4, seed=int(xa))

    for X in xs:                                                    # the back legs ( / ), behind the log
        leg(X + 11, ly - lr - 4, X - 12, feet, GREYWOOD[:-1])
    rod(cv, xs[0], cross_y, xs[1], cross_y, 1.4, GREYWOOD, grain=5, seed=3)   # the stretcher
    for x in range(lx0, lx1):                                       # the log
        for y in range(int(ly - lr), int(ly + lr) + 1):
            v = (y + 0.5 - ly) / lr
            if abs(v) > 1:
                continue
            b = 0.72 - 0.6 * v
            if K.hsh(x // 5 + int(v * 4) * 13, int(v * 6), seed) < 0.32:
                b -= 0.3                                            # furrows in the bark, along the log
            if abs(v) > 0.9:
                b = 0.0 if v > 0 else b - 0.2
            cv.px(x, y, _pick(['char1', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5'], max(0, min(1, b))))
    for y in range(int(ly - lr), int(ly + lr) + 1):                 # the sawn end: rings round the pith
        for x in range(lx1 - 3, lx1 + 4):
            d = math.hypot((x + 0.5 - lx1) / 3.2, (y + 0.5 - ly) / lr)
            if d > 1:
                continue
            if d > 0.86:
                c = 'ash2'
            else:
                ring = int(d * 5) % 2
                c = ('paper3' if y < ly else 'paper2') if ring == 0 else 'wood5'
                if d < 0.15:
                    c = 'wood3'
            cv.px(x, y, c)
    kx = int(lx1 - 22)                                              # the saw kerf, half through
    for y in range(int(ly - lr) - 1, int(ly + 3)):
        cv.px(kx, y, 'char0'); cv.px(kx + 1, y, 'char0'); cv.px(kx + 2, y, 'paper1' if y < ly else 'wood4')
    cv.px(kx - 1, int(ly - lr), 'paper3'); cv.px(kx + 2, int(ly - lr), 'paper2')    # sawdust at the lip of the cut
    for X in xs:                                                    # the front legs ( \ ), in front of the log
        leg(X - 11, ly - lr - 4, X + 12, feet, GREYWOOD)
        cyx = X + 0.5
        for (dx, dy, c) in ((-1, -1, 'paper2'), (0, -1, 'paper3'), (1, -1, 'paper2'), (-1, 0, 'paper1'), (0, 0, 'paper2'),
                            (1, 0, 'paper1'), (-1, 1, 'paper0'), (0, 1, 'paper1'), (1, 1, 'paper0')):
            cv.px(int(cyx) + dx, int(cross_y) + dy, c)              # the lashing at the crossing
    for i in range(70):                                             # the sawdust heap under the cut
        dx = rng.gauss(0, 4.5)
        hh = 4.5 * math.exp(-dx * dx / 30)
        y = feet - rng.uniform(0, hh)
        cv.px(int(kx + dx), int(y), 'paper2' if y < feet - hh * 0.5 else 'paper1')
    for x in range(int(kx - 8), int(kx + 9)):
        if cv.get(x, feet)[3] == 0 and abs(x - kx) < 7:
            cv.px(x, feet, 'paper0')
    contact(cv, 0, w, h - 1)
    return cv


def grindstone2(w=64, h=60, seed=0):
    """A treadle grindstone: the sandstone wheel, speckled and banded with its bedding, its face worn
    dished and its tread showing as a crescent on the right; an iron axle with a square hub and a crank
    with a wooden grip; an A-frame of ash under it; the water trough below the wheel with its water lit
    and drips falling from the stone; the treadle board on the floor; contact shadow."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    R = 19.0
    cx, cy = 26.0, 22.0
    feet = h - 2
    for (xa, xb) in ((cx - 3, cx - 18), (cx + 3, cx + 16)):         # the back A-frame legs
        rod(cv, xa, cy, xb, feet, 1.8, GREYWOOD[:-1], grain=4, seed=int(xa))
    for y in range(int(cy - R) - 1, int(cy + R) + 2):               # the wheel: tread crescent, then face
        for x in range(int(cx - R) - 1, int(cx + R) + 5):
            d_face = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            d_tread = math.hypot(x + 0.5 - cx - 3, y + 0.5 - cy)
            wob = 0.6 * math.sin(math.atan2(y - cy, x - cx) * 5 + seed)
            if d_face <= R + wob:
                a = math.atan2(y + 0.5 - cy, x + 0.5 - cx)
                lit = -(math.cos(a) + math.sin(a)) / 1.414
                dish = d_face / R
                b = 0.55 + 0.25 * lit * dish - 0.15 * (1 - dish)    # dished: the middle a little shaded
                band = math.sin((y + 0.3 * x) * 0.55 + seed)        # the stone's bedding
                b += 0.08 * band
                if K.hsh(x, y, seed + 11) < 0.12:
                    b -= 0.18                                       # grit
                elif K.hsh(x, y, seed + 12) < 0.06:
                    b += 0.15
                if d_face > R - 1.2 + wob:
                    b = 0.75 if lit > 0.2 else 0.2                  # the worn rim, bright where it catches
                cv.px(x, y, _pick(SAND, max(0, min(1, b))))
            elif d_tread <= R + wob:
                cv.px(x, y, 'ashsoil2' if K.hsh(x, y, seed) < 0.7 else 'ashsoil3')   # the tread, in shade
    for k in range(3):                                              # rings worn into the face
        rr = R * (0.45 + 0.17 * k)
        for i in range(90):
            a = i / 90 * 2 * math.pi
            if K.hsh(i // 6, k, seed) < 0.55:
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                cv.px(int(x), int(y), 'ashsoil3' if math.cos(a) + math.sin(a) > 0 else 'paper1')
    for (dx, dy, c) in ((-2, -2, 'ash4'), (-1, -2, 'ash5'), (0, -2, 'ash4'), (1, -2, 'ash3'),
                        (-2, -1, 'ash4'), (-1, -1, 'ash3'), (0, -1, 'ash2'), (1, -1, 'ash2'),
                        (-2, 0, 'ash3'), (-1, 0, 'ash2'), (0, 0, 'char1'), (1, 0, 'ash1'),
                        (-2, 1, 'ash2'), (-1, 1, 'ash1'), (0, 1, 'ash1'), (1, 1, 'char1')):
        cv.px(int(cx) + dx, int(cy) + dy, c)                        # the square hub
    rod(cv, cx + 2, cy, cx + R + 8, cy, 1.0, IRON[1:])              # the axle out the far side
    rod(cv, cx + R + 8, cy, cx + R + 8, cy + 9, 1.0, IRON[1:])      # the crank
    rod(cv, cx + R + 8, cy + 9, cx + R + 13, cy + 9, 1.6, WOOD, grain=2)   # its grip
    for (xa, xb) in ((cx - 9, cx - 15), (cx + 9, cx + 19)):         # the front legs, under the wheel
        rod(cv, xa, cy + R - 4, xb, feet, 2.0, GREYWOOD, grain=4, seed=int(xb))
    ty0, tx0, tx1 = int(cy + R - 3), int(cx - 13), int(cx + 15)     # the trough under the wheel
    for y in range(ty0, ty0 + 9):
        for x in range(tx0, tx1):
            if y == ty0:
                c = 'wood5' if x < (tx0 + tx1) / 2 else 'wood4'
            elif y == ty0 + 8:
                c = 'wood1'
            elif x in (tx0, tx1 - 1):
                c = 'wood3' if x == tx0 else 'wood2'
            else:
                c = 'wood3' if (y - ty0) % 4 == 0 else 'wood4'      # plank seams
                if K.hsh(x // 5, y, seed) < 0.2:
                    c = 'wood3'
            cv.px(x, y, c)
    for x in range(tx0 + 1, tx1 - 1):                               # the water, the wheel's foot dipped in it
        if cv.get(x, ty0 - 1)[3] == 0 or abs(x - cx) > R * 0.6:
            cv.px(x, ty0 - 1, 'mist3' if x < tx0 + 8 else 'mist1')
        cv.px(x, ty0, 'mist2' if x % 5 else 'mist4')
    for (dx, dy) in ((-4, -4), (2, -7), (6, -3)):                    # drips off the stone
        cv.px(int(cx + dx), ty0 + dy, 'mist4'); cv.px(int(cx + dx), ty0 + dy + 1, 'mist2')
    for x in range(int(cx - 20), int(cx + 22)):                     # the treadle board on the floor
        cv.px(x, feet - 1, 'wood5' if x < cx else 'wood4'); cv.px(x, feet, 'wood2')
    rod(cv, cx + 20, feet - 2, cx + R + 8, cy + 11, 0.8, ['ashsoil1', 'ashsoil2', 'ashsoil3'])   # the treadle cord
    contact(cv, 0, w, h - 1)
    return cv


def crate(cv, x0, y0, w, h, ramp, seed=0, open_top=False):
    """One crate: horizontal boards with dark seams, square corner posts with end grain at the top,
    nail heads at each board's ends, a narrow side face in shade; the top open, or boarded."""
    rng = random.Random(seed)
    side = 4
    bh = 5
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            ly = y - y0
            lx = x - x0
            if lx >= w - side:
                c = ramp[1] if (ly % bh) else ramp[0]               # the side face, in shade
                if lx == w - side:
                    c = ramp[0]
            else:
                c = ramp[3] if ly % bh == 1 else ramp[2]
                if ly % bh == 0:
                    c = ramp[0]                                     # the seam between boards
                elif ly % bh == bh - 1:
                    c = ramp[1]
                q = ly % bh + 0.7 * math.sin(lx * 0.12 + ly // bh * 2 + seed)
                if 1 < ly % bh < bh - 1 and abs(q - 2.6) < 0.35:
                    c = ramp[1]                                     # grain
            cv.px(x, y, c)
    for px_ in (x0, x0 + w - side - 4):                             # the corner posts
        for y in range(y0, y0 + h):
            for k in range(4):
                c = ramp[4] if k == 0 else (ramp[3] if k == 1 else (ramp[2] if k == 2 else ramp[1]))
                cv.px(px_ + k, y, c)
        cv.px(px_, y0, ramp[5]); cv.px(px_ + 1, y0, ramp[4]); cv.px(px_ + 2, y0, ramp[3]); cv.px(px_ + 3, y0, ramp[3])
        for yy in range(y0 + 2, y0 + h - 1, bh):                    # nail heads
            cv.px(px_ + 1, yy, 'ash2'); cv.px(px_ + 2, yy, 'char1')
            if rng.random() < 0.5:
                cv.px(px_ + 2, yy + 1, 'copper1')                   # a rust run
    for x in range(x0, x0 + w):
        cv.px(x, y0 + h - 1, ramp[0])
    if open_top:
        for x in range(x0 + 4, x0 + w - side - 4):
            cv.px(x, y0, ramp[1]); cv.px(x, y0 + 1, ramp[0])        # the dark inside, past the top board


def crate_stack2(w=60, h=56, seed=0):
    """Two crates stacked, the top one smaller and set back, open, bark curls and kindling standing in
    it; boards, seams, nails, corner posts; contact shadow."""
    cv = Canvas(w, h)
    crate(cv, 0, h - 27, w - 2, 26, GREYWOOD, seed=seed)
    tw, th = w - 14, 20
    tx, ty = 5, h - 27 - th + 1
    rng = random.Random(seed + 1)
    for i in range(9):                                              # kindling and bark curls in the top crate
        x = tx + 5 + i * (tw - 14) / 8 + rng.uniform(-1, 1)
        L = rng.randint(5, 10)
        rod(cv, x, ty + 2, x + rng.uniform(-2, 2), ty + 2 - L, 1.0 if i % 3 else 1.5,
            WOOD if i % 2 else ['ash2', 'ash3', 'ash4', 'ash5'], grain=0)
        if i % 3 == 0:
            cv.px(int(x) - 1, ty + 1 - L, 'copper2'); cv.px(int(x), ty - L, 'copper3')
    crate(cv, tx, ty, tw, th, WOOD, seed=seed + 2, open_top=True)
    contact(cv, 0, w, h - 1)
    return cv


def firewood_bundle2(w=34, seed=0):
    """A bundle of split firewood tied for sale, seen end on: a packed round of sticks, each its own
    size with its bark rind and its rings, girdled by a twine band knotted on top; contact shadow."""
    rng = random.Random(seed)
    R = w / 2 - 2
    cv = Canvas(w, w)
    cx, cy = w / 2, w / 2
    pts = [(0.0, 0.0)]
    for k in range(6):
        a = k / 6 * 2 * math.pi + 0.3
        pts.append((R * 0.64 * math.cos(a), R * 0.64 * math.sin(a)))
    pts.sort(key=lambda p: p[1])
    r0 = R * 0.38
    for (dx, dy) in pts:
        r = r0 * rng.uniform(0.86, 1.02)
        piece = log_end(r, 'round', 0, seed=rng.randint(0, 99))
        cv.blit(K.outlined(piece), int(round(cx + dx - piece.w / 2 - 1)), int(round(cy + dy - piece.h / 2 - 1)))
    for i in range(160):                                            # the twine band round the bundle
        a = i / 160 * 2 * math.pi
        x, y = cx + (R + 0.6) * math.cos(a), cy + (R + 0.6) * math.sin(a)
        if cv.get(int(x), int(y))[3]:
            lit = -(math.cos(a) + math.sin(a))
            cv.px(int(x), int(y), 'paper3' if lit > 0.3 else ('paper2' if lit > -0.6 else 'paper1'))
    kx, ky = int(cx), int(cy - R - 1)
    for (dx, dy, c) in ((-1, 0, 'paper3'), (0, 0, 'paper4'), (1, 0, 'paper2'), (-2, -1, 'paper2'), (2, -1, 'paper1'),
                        (-3, -1, 'paper1'), (3, -2, 'paper1')):
        cv.px(kx + dx, ky + dy, c)
    contact(cv, 2, w - 2, w - 1)
    return cv


# ================================================================ second pass: antlers, pelts, kettle
BONE = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'paper1', 'paper2', 'paper3', 'paper4']


def cast_shadow(cv, dx=2, dy=3, alpha=86):
    """Add a soft cast shadow on the wall behind a painted (already outlined) sprite: its silhouette
    offset down and right, translucent, only where the sprite is not. The canvas grows by dx, dy."""
    out = Canvas(cv.w + dx, cv.h + dy)
    out.a[:cv.h, :cv.w] = cv.a
    m = np.zeros((out.h, out.w), bool)
    m[dy:dy + cv.h, dx:dx + cv.w] = cv.a[..., 3] > 200
    put = m & (out.a[..., 3] == 0)
    out.a[put] = (22, 18, 26, alpha)
    return out


def _bez(pts, t):
    while len(pts) > 1:
        pts = [((1 - t) * p[0] + t * q[0], (1 - t) * p[1] + t * q[1]) for p, q in zip(pts, pts[1:])]
    return pts[0]


def _tube(cv, path, r0, r1, v0, v1, seed=0, pearl=0.0, shade=0.0, n=None):
    """Paint a tapering bone/horn tube along a Bezier path as overlapping discs, each lit from the upper
    left; the value runs v0 at the base to v1 at the tip on the BONE ramp; pearling roughens the base."""
    L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))
    n = n or max(8, int(L * 2.2))
    for i in range(n + 1):
        t = i / n
        x, y = _bez(path, t)
        r = r0 + (r1 - r0) * t
        for yy in range(int(y - r - 1), int(y + r + 2)):
            for xx in range(int(x - r - 1), int(x + r + 2)):
                dx, dy = xx + 0.5 - x, yy + 0.5 - y
                d = math.hypot(dx, dy)
                if d > r:
                    continue
                lit = -(dx + dy) / (1.414 * max(r, 0.6))
                v = v0 + (v1 - v0) * t + 0.3 * lit + shade
                if d > r - 0.7 and lit < -0.2:
                    v -= 0.18                                       # the turned-away edge
                if t < pearl and K.hsh(xx, yy, seed) < 0.2 and d > r * 0.35:
                    v -= 0.14                                       # pearling: the rough knobs near the base
                elif r > 1.4 and abs(abs(dx * (-math.sin(0)) + dy) - r * 0.4) < 0.3 and K.hsh(int(t * 12), 0, seed + 3) < 0.5:
                    v -= 0.08                                       # grooves along the beam
                cv.px(xx, yy, _pick(BONE, max(0.0, min(1.0, v))))


def _antler(cv, beam, r0, tines, seed=0, shade=0.0):
    """One antler: the burr (coronet) at its base, a beam along `beam` tapering, tines (t, dx, dy) budding
    off the beam's upper side and tapering to polished pale tips."""
    bx, by = beam[0]
    for k in range(18):                                             # the burr: knobbed ring round the base
        a = k / 18 * 2 * math.pi
        rr = r0 + 1.1 + 0.6 * K.hsh(k, 1, seed)
        x, y = bx + rr * math.cos(a), by + rr * 0.8 * math.sin(a)
        lit = -(math.cos(a) + math.sin(a))
        cv.px(int(x), int(y), 'paper1' if lit > 0.4 else ('ashsoil4' if lit > -0.5 else 'ashsoil2'))
    _tube(cv, beam, r0, 0.9, 0.22, 0.95, seed=seed, pearl=0.45, shade=shade)
    for (t, dx, dy) in tines:
        x0, y0 = _bez(beam, t)
        r = r0 + (0.9 - r0) * t
        path = [(x0, y0), (x0 + dx * 0.4, y0 + dy * 0.6), (x0 + dx, y0 + dy)]
        _tube(cv, path, max(1.0, r * 0.95), 0.55, 0.3 + 0.5 * t, 1.08, seed=seed + int(t * 10), pearl=0.25, shade=shade)
    for k in range(18):                                             # burr in front of the beam's root
        a = k / 18 * 2 * math.pi
        if math.sin(a) > -0.2:
            rr = r0 + 1.0 + 0.6 * K.hsh(k, 2, seed)
            x, y = bx + rr * math.cos(a), by + rr * 0.8 * math.sin(a)
            cv.px(int(x), int(y), 'ashsoil4' if math.cos(a) < 0.3 else 'ashsoil2')
            if K.hsh(k, 3, seed) < 0.4:
                cv.px(int(x), int(y) - 1, 'paper1')


def antler_mount(w=72, h=58, seed=0):
    """A shed-pair skull-cap mount on a carved shield plaque, turned three-quarters: the near antler
    larger and lower, its beam sweeping out and forward, the far one smaller and in shade; burrs knobbed
    at the bases, pearling on the lower beams, the tines tapering to polished cream tips. The plaque is
    carved ash: bevelled, grained, held to the logs by two pegs. A cast shadow falls on the wall."""
    cv = Canvas(w, h)
    cx = w / 2
    top, bot = 32, h - 3
    for y in range(top, bot + 1):                                   # the shield plaque
        t = (y - top) / (bot - top)
        hw = 10.5 * (1 - max(0, t - 0.45) ** 1.6 * 2.4) if t > 0.45 else 10.5
        hw = max(0.8, hw)
        for x in range(int(cx - hw), int(math.ceil(cx + hw))):
            lx, rx = x + 0.5 - (cx - hw), (cx + hw) - (x + 0.5)
            ty = y - top
            if y == top and (x // 3) % 2:
                continue                                            # the scalloped top edge
            if lx < 1.6 or ty < 1:
                c = 'wood6' if ty < 1 or lx < 1 else 'wood5'        # bevel catching the light
            elif rx < 1.6 or y >= bot - 1 + (0 if t < 0.9 else 0):
                c = 'wood2' if rx < 1 else 'wood3'                  # bevel in shade
            else:
                c = 'wood4'
                q = x + 1.2 * math.sin(y * 0.35 + x * 0.2)
                if abs((q - cx) % 4 - 2) < 0.45:
                    c = 'wood3'                                     # grain
                if K.hsh(x, y, seed + 21) < 0.05:
                    c = 'wood5'
            cv.px(x, y, c)
    for (px_, py_) in ((cx - 6, bot - 9), (cx + 5, bot - 9)):       # the two pegs
        for (dx, dy, c) in ((0, 0, 'wood6'), (1, 0, 'wood4'), (0, 1, 'wood3'), (1, 1, 'wood1')):
            cv.px(int(px_) + dx, int(py_) + dy, c)
    for y in range(top - 3, top + 6):                               # the skull cap, bone, turned a little right
        for x in range(int(cx - 7), int(cx + 8)):
            d = ((x + 0.5 - cx - 0.5) / 6.5) ** 2 + ((y + 0.5 - top - 1.5) / 4.0) ** 2
            if d <= 1:
                lit = -((x - cx) / 6.5 + (y - top - 1.5) / 4.0)
                v = 0.55 + 0.28 * lit
                if abs(x + 0.5 - cx - 1) < 0.6 and y > top - 2:
                    v = 0.3                                         # the suture
                cv.px(x, y, _pick(BONE, max(0.0, min(1.0, v))))
    # the far antler (left, smaller, in shade), then the near one over it
    _antler(cv, [(cx - 3.5, top - 2), (cx - 19, top - 4), (cx - 30, top - 11), (cx - 27, top - 28)], 2.1,
            [(0.14, 3, -8), (0.42, 5, -11), (0.64, 5, -10), (0.86, 3, -5)], seed=seed + 1, shade=-0.1)
    _antler(cv, [(cx + 4, top - 1), (cx + 21, top - 3), (cx + 33, top - 11), (cx + 29, top - 30)], 2.7,
            [(0.12, -6, -8), (0.38, -4, -13), (0.6, -5, -12), (0.84, -4, -6)], seed=seed + 2)
    return cast_shadow(K.outlined(cv), 2, 3)


def sill_antlers(w=52, h=24, seed=0):
    """A loose pair of shed antlers lying on the sill as they were dropped: the far one lying behind with
    its tines up, the near one turned the other way and crossing in front of its butt; burrs at the
    butts, pearled lower beams, polished cream tips; contact shadow."""
    cv = Canvas(w, h)
    _antler(cv, [(w - 7, h - 9), (w - 22, h - 12), (18, h - 12), (8, h - 17)], 1.8,
            [(0.3, 0, -7), (0.6, -1, -7), (0.85, -2, -4)], seed=seed + 4, shade=-0.14)
    _antler(cv, [(6, h - 4), (18, h - 3), (34, h - 5), (w - 6, h - 11)], 2.3,
            [(0.22, 1, -9), (0.5, 2, -10), (0.76, 2, -6)], seed=seed + 5)
    contact(cv, 2, w - 2, h - 1)
    return cv


def hoop_pelt(w=52, h=70, kind='grey', seed=0):
    """A hide stretched to dry on a bent-sapling hoop: the hoop an uneven oval of peeled sapling, its two
    ends overlapped and lashed at the top; the hide inside it laced to the hoop with rawhide in a zigzag;
    the hide's outline ragged and uneven - leg flaps of different lengths, a tail flap, the neck flap at
    the top - its edges curling to show the pale flesh side; the fur in directional clumps flowing out
    from the spine, a darker dorsal stripe with lit guard hairs, paler belly fur at the edges. No head.
    A cast shadow on the wall."""
    rng = random.Random(seed)
    FUR = {'grey': ['char1', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6'],
           'brown': ['char1', 'ashsoil1', 'wood2', 'wood3', 'ashsoil4', 'ashsoil5', 'paper1']}[kind]
    BELLY = {'grey': 'paper2', 'brown': 'paper1'}[kind]
    cv = Canvas(w, h)
    cx, cy = w / 2, h / 2 + 1
    Rx, Ry = w / 2 - 2, h / 2 - 3
    # the hide: a ragged radial outline with flaps
    flaps = [(-2.45, 0.24, 1.06), (-0.72, 0.2, 1.0), (2.5, 0.23, 1.06), (0.62, 0.2, 1.03),   # legs (angle, width, reach)
             (-1.57, 0.26, 0.9), (1.64, 0.11, 1.08)]                                         # neck flap, tail
    flaps = [(a + rng.uniform(-0.12, 0.12), wd, re * rng.uniform(0.92, 1.04)) for (a, wd, re) in flaps]

    def hide_r(a):
        r = 0.68 + 0.04 * math.sin(a * 3 + seed) + 0.025 * math.sin(a * 7 + 1.3 * seed)
        for (fa, wd, re) in flaps:
            da = math.atan2(math.sin(a - fa), math.cos(a - fa))
            r = max(r, re * math.exp(-(da / wd) ** 2 * 2.2) + (0.02 * math.sin(a * 23 + seed)))
        return r
    yy, xx = np.mgrid[0:h, 0:w]
    nx, ny = (xx + 0.5 - cx) / Rx, (yy + 0.5 - cy) / Ry
    ang = np.arctan2(ny, nx)
    rad = np.hypot(nx, ny)
    hr = np.vectorize(hide_r)(ang) * 0.86
    hide = rad <= hr
    edge_d = (hr - rad) * min(Rx, Ry)                               # px from the hide's edge
    for y, x in zip(*np.nonzero(hide)):
        sx = (x + 0.5 - cx) / Rx                                    # -1..1 across
        ed = edge_d[y, x]
        v = 0.62 - 0.22 * sx - 0.12 * (y / h)
        spine = abs(x + 0.5 - cx - 0.6 * math.sin(y * 0.15)) < 2.2 and 8 < y < h - 10
        if spine:
            v -= 0.28                                               # the dark dorsal stripe
        # fur clumps: strokes flowing out from the spine and down
        fx = abs(x + 0.5 - cx)
        flow = (y * 0.7 - fx * 0.45)
        ph = (flow + 1.6 * K.hsh(int(fx // 3), 0, seed) * 3) % 3.0
        k = K.hsh(int(fx // 2), int(flow // 3.0), seed)
        if ph < 0.8 and k < 0.6:
            v -= 0.13                                               # the shadow under a clump
        elif ph > 2.3 and k > 0.35:
            v += 0.1                                                # the clump's lit tip
        if spine and ph > 2.3 and (x + y) % 2 == 0:
            v += 0.24                                               # guard hairs catching light on the spine
        c = _pick(FUR, max(0.0, min(1.0, v)))
        if ed < 2.2 and not spine:
            c = BELLY if v > 0.45 else FUR[4]                       # pale belly fur toward the edges
        if ed < 1.0:
            a = ang[y, x]
            if math.sin(a * 5 + seed) > 0.2:
                c = 'paper3' if math.cos(a) + math.sin(a) < 0 else 'paper1'   # the edge curling, flesh side out
            else:
                c = FUR[1]
        cv.px(x, y, c)
    # the hoop: a bent sapling, peeled, uneven, the ends lashed at the top
    for i in range(260):
        a = i / 260 * 2 * math.pi
        wob = 1 + 0.025 * math.sin(a * 3 + seed) + 0.015 * math.sin(a * 5)
        x, y = cx + Rx * wob * math.cos(a), cy + Ry * wob * math.sin(a)
        lit = -(math.cos(a) + math.sin(a)) / 1.414
        for (dx, dy, dv) in ((0, 0, 0.0), (math.cos(a) * 0.9, math.sin(a) * 0.9, -0.25), (-math.cos(a) * 0.9, -math.sin(a) * 0.9, 0.1)):
            v = 0.55 + 0.3 * lit + dv
            if K.hsh(i // 9, 0, seed + 5) < 0.25:
                v -= 0.2                                            # a knot or bark left on
            cv.px(x + dx, y + dy, _pick(WOOD[1:], max(0, min(1, v))))
    for k in range(6):                                              # the overlapped ends, lashed
        x = cx - 3 + k
        for dy in (-1, 0, 1):
            cv.px(x, cy - Ry + dy, 'paper3' if (k + dy) % 2 else 'paper1')
    for (dx, dy, c) in ((-4, -2, 'wood4'), (-5, -3, 'wood3'), (4, -2, 'wood4'), (5, -3, 'wood3')):
        cv.px(cx + dx, cy - Ry + dy, c)                             # the sapling ends sticking past the lashing
    for y in range(0, int(cy - Ry)):                                # the thong to the nail
        cv.px(cx, y, 'copper2' if y % 2 else 'copper1')
    oc = K.outlined(cv)
    # the rawhide lacing: zigzag from hide edge to hoop
    nl = 12
    pts_h, pts_o = [], []
    for i in range(nl):
        a = -math.pi + (i + 0.5) / nl * 2 * math.pi
        r = hide_r(a) * 0.86 - 0.03
        pts_h.append((cx + Rx * r * math.cos(a), cy + Ry * r * math.sin(a)))
        a2 = a + math.pi / nl
        pts_o.append((cx + (Rx - 0.5) * math.cos(a2), cy + (Ry - 0.5) * math.sin(a2)))
    for i in range(nl):
        for (p0, p1) in ((pts_h[i], pts_o[i]), (pts_o[i], pts_h[(i + 1) % nl])):
            L = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 1.3))
            for j in range(L + 1):
                t = j / L
                x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
                if not hide[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))] and oc.get(x + 1, y + 1)[3] == 0:
                    oc.px(x + 1, y + 1, 'ashsoil5' if t < 0.5 else 'ashsoil4')
        hx, hy = pts_h[i]
        oc.px(hx + 1, hy + 1, 'char1')                                      # the hole cut in the hide
    return cast_shadow(oc, 2, 3)


def kettle2(seed=0):
    """A cast-iron kettle in three-quarter view, sitting on three short feet: a squat belly swelling
    from the shoulder, the casting flange round its widest part; a lid with a turned rim seated in the
    mouth and a knob; a spout with real thickness rising from the belly to a dark opening; the bail
    standing up from two cast ears with a turned wooden grip; the iron lit by a bright specular band on
    the upper left, a warm rim light from the fire below, soot dulling the lower half, pitting in the
    casting, rust at the lid seat and the spout root; a contact shadow on the mantel. Returns the
    canvas with .spout = (x, y) of the spout opening."""
    W, H = 50, 44
    cv = Canvas(W, H)
    cx, cy = 21.0, 29.0
    Rx, Rt, Rb = 15.0, 13.0, 10.0                                   # belly half-width, height above / below the flange
    IR = ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6']

    def hw(y):
        if y <= cy:
            t = (cy - y) / Rt
            return Rx * math.sqrt(max(0.0, 1 - t ** 2.2)) if t <= 1 else -1
        t = (y - cy) / Rb
        return (Rx * math.sqrt(max(0.0, 1 - t ** 2.6)) if t <= 1 else -1)
    # the bail first (it stands behind the lid, in front of nothing)
    ex0, ex1, ey = cx - 11.5, cx + 11.5, cy - 9
    for i in range(90):
        a = i / 89 * math.pi
        x = cx - 11.5 * math.cos(a) - 2.5 * math.sin(a)
        y = ey - 17 * math.sin(a)
        if abs(a - math.pi / 2) < 0.28:
            continue
        cv.px(x, y, 'ash4' if a < 1.4 else ('ash2' if a < 2.2 else 'ash1'))
        cv.px(x + 1, y, 'char1')
    rod(cv, cx - 7, ey - 17, cx + 3, ey - 17, 1.7, WOOD, grain=2, seed=4)   # the wooden grip
    # the body
    for y in range(int(cy - Rt), int(cy + Rb) + 1):
        h_ = hw(y + 0.5)
        if h_ <= 0:
            continue
        for x in range(int(cx - h_), int(math.ceil(cx + h_))):
            u = (x + 0.5 - cx) / h_
            vy = (y + 0.5 - cy) / (Rt if y < cy else Rb)
            nz = math.sqrt(max(0.0, 1 - u * u * 0.85))
            lit = (-0.62 * u - 0.55 * vy + 0.55 * nz)
            v = 0.32 + 0.38 * lit
            if -0.66 < u < -0.34 and -0.8 < vy < 0.2:
                v = 0.97 if -0.56 < u < -0.46 and -0.65 < vy < -0.05 else max(v, 0.68)   # the specular band
            if y > cy + 1:
                v -= 0.14                                           # soot on the lower half
                if K.hsh(x, y, seed + 9) < 0.25:
                    v -= 0.08
            elif K.hsh(x, y, seed + 7) < 0.07:
                v -= 0.18                                           # pitting in the casting
            if u > 0.86 and 0.05 < vy < 0.8 and x + 1 >= int(math.ceil(cx + h_)) - 1:
                cv.px(x, y, 'copper1' if vy < 0.5 else 'lamp0'); continue   # a thin warm rim light from the fire
            if abs(u) > 0.93:
                v -= 0.2
            cv.px(x, y, _pick(IR, max(0.0, min(1.0, v))))
    for x in range(int(cx - Rx) - 1, int(cx + Rx) + 2):             # the casting flange at the widest part
        u = (x + 0.5 - cx) / Rx
        if abs(u) <= 1.05:
            cv.px(x, int(cy), 'ash3' if u < -0.2 else ('ash1' if u < 0.6 else 'char1'))
            cv.px(x, int(cy) + 1, 'char0')
    # the mouth and the lid
    my = cy - Rt + 2.2
    for y in range(int(my - 3), int(my + 3)):
        for x in range(int(cx - 9), int(cx + 10)):
            d = ((x + 0.5 - cx) / 8.8) ** 2 + ((y + 0.5 - my) / 2.6) ** 2
            if d <= 1:
                lit = -((x + 0.5 - cx) / 8.8 + (y + 0.5 - my) / 2.6)
                c = 'ash4' if lit > 0.5 else ('ash3' if lit > -0.2 else 'ash1')
                if d > 0.72:
                    c = 'ash5' if (y < my and x < cx) else ('char1' if y >= my else 'ash2')   # the lid's turned rim
                cv.px(x, y, c)
    for x in range(int(cx - 9), int(cx + 10)):                      # the seat line under the rim
        cv.px(x, int(my + 2.4 * math.sqrt(max(0, 1 - ((x + 0.5 - cx) / 8.8) ** 2))) + 1, 'char0')
    for (dx, dy, c) in ((-1, -3, 'ash5'), (0, -3, 'ash4'), (1, -3, 'ash2'), (-1, -2, 'ash3'), (0, -2, 'ash2'),
                        (1, -2, 'char1'), (0, -1, 'char1'), (-2, -2, 'ash2'), (2, -2, 'char1')):
        cv.px(int(cx) + dx, int(my) + dy, c)                        # the knob
    # the ears for the bail
    for ex in (ex0, ex1):
        for (dx, dy, c) in ((0, 0, 'ash3'), (1, 0, 'ash1'), (0, 1, 'ash2'), (1, 1, 'char1'), (0, -1, 'ash4')):
            cv.px(int(ex) + dx, int(ey) + dy, c)
    # the spout: a tapering tube from the belly up and out, with an opening
    sp = [(cx + 11, cy - 2), (cx + 18, cy - 4), (cx + 22, cy - 10), (cx + 26, cy - 16)]
    _sp_pal = ['char0', 'char1', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5']
    n = 40
    for i in range(n + 1):
        t = i / n
        x, y = _bez(sp, t)
        r = 3.2 - 1.6 * t
        for yy in range(int(y - r - 1), int(y + r + 2)):
            for xx in range(int(x - r - 1), int(x + r + 2)):
                dx, dy = xx + 0.5 - x, yy + 0.5 - y
                if dx * dx + dy * dy > r * r:
                    continue
                lit = -(dx + dy) / (1.414 * r)
                v = 0.45 + 0.4 * lit
                if lit < -0.6:
                    v = 0.05
                cv.px(xx, yy, _pick(_sp_pal, max(0, min(1, v))))
    tx, ty = _bez(sp, 1.0)
    for (dx, dy, c) in ((-1, -1, 'ash5'), (0, -2, 'ash4'), (1, -2, 'ash3'), (0, -1, 'char0'), (1, -1, 'char0'), (2, -1, 'ash2')):
        cv.px(int(tx) + dx, int(ty) + dy, c)                        # the opening, its lit lip
    for (dx, dy) in ((0, 0), (0, 1)):
        cv.px(int(cx + 10) + dx, int(cy - 1) + dy, 'copper0')      # a little rust where the spout joins
    # three short feet and the contact shadow
    fy = int(cy + Rb)
    for fx in (cx - 9, cx + 8, cx - 1):
        for (dx, dy, c) in ((0, 0, 'ash1'), (1, 0, 'char1'), (0, 1, 'char1'), (1, 1, 'char0'), (0, 2, 'char0'), (1, 2, 'char0')):
            cv.px(int(fx) + dx, fy + dy, c)
    for x in range(int(cx - 14), int(cx + 15)):
        if cv.get(x, fy + 3)[3] == 0:
            cv.px(x, fy + 3, 'char1')
    cv.spout = (int(tx), int(ty) - 2)
    return cv
