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
