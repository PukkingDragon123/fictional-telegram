"""The Ashwood hut's things: wood, bark, syrup, mushrooms, tools and furniture.

Every painter takes its size and draws at that size (a shelf jar, a 32 px icon and a 64 px icon are
three drawings by the same recipe, never a resize): the silhouette is built from hand-set
proportions, shaded as a solid from the upper left (shade.paint / shade.lathe_shade) in one
ash_palette ramp per material, then given its details by hand: rings in the end grain, fissures in
the bark, the rope round a bundle, the glint on the glass. Sprites come back as Canvases without an
outline; ash_kit.outlined() adds the selective outline when they are placed.
"""
import math
import random

import numpy as np

from pixel import Canvas, PAL, RAMPS, step, text
import shade as SH
import ash_kit as K
from ash_kit import tone, hsh, stamp, stamp_canvas, clump_canvas

# material ramps (dark -> light)
ASHW = ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6', 'ash7']
ASHW_LIT = ['ash2', 'ash3', 'ash4', 'ash5', 'ash6', 'ash7', 'ash8']
WARMW = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'ashsoil6']
CHARW = ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']
IRON = ['char0', 'char1', 'char2', 'ash2', 'ash3', 'ash4', 'ash6']
GLASS = ['mist0', 'mist1', 'mist2', 'mist3', 'mist4', 'mist5', 'mist6']
SYRUP = ['spirit0', 'spirit1', 'lamp1', 'lamp2', 'lamp3', 'lamp4', 'lamp5']
CLAY = ['copper0', 'copper1', 'copper2', 'copper3', 'copper4']
GREYCLAY = ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'ashsoil6']
BERRY = ['mistberry0', 'mistberry1', 'mistberry2', 'mistberry3', 'mistberry4', 'mistberry5']
ROOT = ['silroot0', 'silroot1', 'silroot2', 'silroot3', 'silroot4', 'silroot5']
SPIRIT = ['spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4', 'spirit5']
ROPE = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
STONE = ['stone0', 'stone1', 'stone2', 'stone3', 'stone4']
MOSS = ['ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5']
LAMP = ['lamp0', 'lamp1', 'lamp2', 'lamp3', 'lamp4', 'lamp5']


def _mask_ellipse(w, h, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def _paint(mask, ramp, cv=None, profile='round', amb=0.25, spec=0.0, spec_col=None, R=None, ox=0, oy=0):
    return SH.paint(mask, ramp, R=R, profile=profile, amb=amb, spec=spec, spec_col=spec_col, canvas=cv, ox=ox, oy=oy)


def end_grain(cv, cx, cy, rx, ry, kind='ash', crack=True, bark=True):
    """The sawn end of a log: pale end grain lit on its upper left, rings round a darker pith, a one
    pixel rim of bark (lit on the left, near black on the right), a drying check from the pith."""
    pale = {'ash': ['paper1', 'paper2', 'paper3', 'paper4'], 'char': ['ash2', 'ash3', 'ash4', 'ash5'],
            'heart': ['spirit1', 'spirit2', 'spirit3', 'spirit4']}[kind]
    R = max(rx, ry)
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(u, v)
            if d > 1.0:
                continue
            lit = -0.6 * u - 0.75 * v
            i = 2 if lit > -0.35 else 1
            if lit > 0.5:
                i = 3
            if R >= 3.5 and 0.3 < d < 0.85 and abs(d * R - round(d * R / 2.0) * 2.0) < 0.5:
                i -= 1                                      # a ring every two pixels
            c = pale[max(0, min(3, i))]
            if d < 0.22 and R >= 3:
                c = 'spirit2' if kind == 'ash' else pale[0]          # the pith: the old violet at the heart
            if bark and d > 1.0 - 1.0 / max(1.5, min(rx, ry)):
                c = 'ash3' if lit > 0.15 else ('char2' if lit > -0.4 else 'char1')
            cv.px(x, y, c)
    if crack and R >= 4:
        for k in range(int(R * 0.75)):
            cv.px(int(cx + k * 0.7), int(cy - k * 0.25 + 0.5), pale[0])


# ---------------------------------------------------------------- bark
def bark_curl(w, h, kind='ash', seed=0):
    """A sheet of bark rolled on itself like a quill: the rough fissured outside, the smooth inner face
    showing along the lip where the sheet curls in and in the spiral at the near end (pale for ash
    bark, near black for charred, violet for heartbark); the far end torn ragged."""
    cv = Canvas(w, h)
    outer = {'ash': ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6'], 'char': CHARW,
             'heart': ['char1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6']}[kind]
    inner = {'ash': ['ashsoil2', 'ashsoil4', 'ashsoil5', 'ashsoil6'], 'char': ['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4'],
             'heart': ['spirit1', 'spirit2', 'spirit3', 'spirit4']}[kind]
    r = (h - 1) / 2.0
    ex = max(1.5, r * 0.62)                       # the near end's half width (an ellipse)
    yy, xx = np.mgrid[0:h, 0:w]
    rag = np.array([int(hsh(y, seed, 7) * max(1, r * 0.6)) for y in range(h)])
    m = (np.abs(yy + 0.5 - h / 2) <= r) & (xx + 0.5 >= ex) & (xx < w - 1 - rag[:, None])
    _paint(m, outer, cv, R=max(2.0, r))
    # fissures along the outside, short and long
    if h >= 7:
        for y in range(1, h - 1):
            x = int(ex) + int(hsh(y, seed) * 5)
            while x < w - 3:
                ln = 2 + int(hsh(x, y, seed) * (5 if h > 10 else 3))
                if hsh(x, y, seed + 2) < 0.55:
                    for k in range(ln):
                        if m[y, min(w - 1, x + k)]:
                            cv.px(x + k, y, outer[0] if y > h / 2 else outer[1])
                x += ln + 2 + int(hsh(y, x, seed + 1) * 5)
    # the lip: the inner face showing along the top where the sheet curls over
    lip = max(1, int(round(h * 0.16)))
    for x in range(int(ex), w - 1):
        for k in range(lip):
            y = k
            if m[y, x] or (y + 1 < h and m[y + 1, x]):
                cv.px(x, y, inner[3] if k == 0 else inner[2])
        if m[lip, x]:
            cv.px(x, lip, outer[1])                    # the shadow under the lip
    # the near end: the roll seen end-on, a spiral of bark and inner face
    for y in range(h):
        for x in range(int(ex * 2) + 1):
            u, v = (x + 0.5 - ex) / ex, (y + 0.5 - h / 2) / (r + 0.01)
            d = math.hypot(u, v)
            if d > 1.0:
                continue
            ang = math.atan2(v, u)
            sp = (d * 2.0 - ang / (2 * math.pi)) % 1.0
            lit = -0.6 * u - 0.7 * v
            if d > 0.8:
                c = outer[2] if lit < 0.1 else outer[4]
            elif sp < 0.3 and r >= 2.5:
                c = outer[1]
            else:
                c = inner[2] if lit > -0.1 else inner[1]
                if lit > 0.55:
                    c = inner[3]
            if d < 0.22 and r >= 3:
                c = 'char0' if kind != 'heart' else 'spirit0'
            cv.px(x, y, c)
    return cv


def bark_bundle(w, h, kind='ash', seed=0):
    """Strips of bark stacked and tied with two turns of rope."""
    cv = Canvas(w, h)
    n = max(2, h // 5)
    sh = h / n
    for i in range(n):
        y0 = int(round(i * sh * 0.9))
        ch = int(round(sh * 1.35)) + 1
        off = int(hsh(i, seed) * 3)
        c = bark_curl(w - off - 1, min(h - y0, ch), kind, seed + i)
        cv.blit(c, off, y0)
    for rx in (int(w * 0.3), int(w * 0.68)):
        for y in range(h):
            if cv.get(rx, y)[3]:
                cv.px(rx, y, 'paper3' if y % 3 else 'paper1')
                if cv.get(rx + 1, y)[3]:
                    cv.px(rx + 1, y, 'paper2' if y % 3 else 'paper1')
    return cv


# ---------------------------------------------------------------- wood
def split_end(cv, cx, cy, r, a0, spread=1.9):
    """The end of a split log: a wedge of the round, the pith at its point, the rings as arcs, bark on
    the outer arc, the split faces flat and pale."""
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if d > r:
                continue
            ang = math.atan2(dy, dx)
            da = math.atan2(math.sin(ang - a0), math.cos(ang - a0))
            if abs(da) > spread / 2 and d > 0.8:
                continue
            ring = (d * 0.7) % 1.0
            lit = -0.55 * math.cos(ang) - 0.75 * math.sin(ang)
            c = 'ash6' if lit > 0.2 else 'ash5'
            if ring < 0.28 and d > 1.0:
                c = 'ash4'
            if d > r - 1.1:
                c = 'char1' if lit < 0.2 else 'ash3'          # the bark on the outer arc
            elif abs(abs(da) - spread / 2) < 0.6 / max(1.0, d) + 0.12:
                c = 'ash7' if lit > -0.3 else 'ash4'           # the split faces
            cv.px(x, y, c)


def firewood_bundle(w, h, seed=0, tied=True):
    """Short ash rounds stacked three and two, sawn ends toward you (rings, a check, bark rims), tied
    with a band of rope."""
    cv = Canvas(w, h)
    r = max(2.6, min((w - 1) / 6.0, (h - 1) / 3.8))
    rows = [(h - r - 0.5, 3, 0.0), (h - r * 2.75 - 0.5, 2, r)]
    k = 0
    for (cy, n, off) in rows:
        for i in range(n):
            cx = (w - n * 2 * r) / 2 + r + i * 2 * r + 0.25 * ((i + k) % 2)
            kind = 'ash' if (i + k) % 5 else 'char'
            end_grain(cv, cx, cy, r * 0.98, r * 0.96, kind, crack=(i + k) % 2 == 0, bark=True)
        k += 1
    if tied:
        ty = int(h - r * 1.85)
        for x in range(w):
            if cv.get(x, ty)[3]:
                cv.px(x, ty, 'paper3' if x % 3 else 'paper1')
                if h >= 20:
                    cv.px(x, ty + 1, 'paper2' if x % 3 else 'paper1')
    return cv


def plank_stack(w, h, seed=0):
    """Sawn ash planks in a stack: lit tops, dark gaps, the end grain at the near end."""
    cv = Canvas(w, h)
    th = max(2, h // 5)
    n = max(2, h // th)
    depth = max(2, w // 7)
    for i in range(n):
        y = h - (i + 1) * th
        off = int(hsh(i, seed) * max(1, w // 10))
        x0, x1 = off, w - depth - 1 + off // 2
        for x in range(x0, min(w, x1)):
            for k in range(th):
                c = 'ash6' if k == 0 else ('ash4' if k < th - 1 else 'ash2')
                cv.px(x, y + k, c)
        # the top of the uppermost plank, seen from above
        if i == n - 1:
            for k in range(1, depth):
                for x in range(x0 + k, min(w, x1 + k)):
                    cv.px(x, y - k, 'ash6' if k > 1 else 'ash7')
            for x in range(x0 + 2, min(w, x1), 5):
                cv.px(x + 1, y - depth // 2, 'ash5')
        # the end grain on the right end, receding
        for k in range(depth):
            for j in range(th):
                cv.px(min(w - 1, x1 + k), y - k + j, 'ash5' if j == 0 else ('ash4' if (j + k) % 3 else 'ash3'))
    K.WG.grain_pass(cv, 0, 0, w, h, 'h', seed=seed + 3.0, board=th, contrast=0.5, ramps=('ash',))
    return cv


def log_round(w, h, kind='ash', seed=0, bark=True):
    """A log lying across, its sawn end toward you on the right."""
    cv = Canvas(w, h)
    r = h / 2.0 - 0.5
    m = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    m |= (xx < w - r * 0.6) & (np.abs(yy + 0.5 - h / 2) <= r)
    m |= ((xx + 0.5 - r * 0.6) / (r * 0.6)) ** 2 + ((yy + 0.5 - h / 2) / r) ** 2 <= 1
    _paint(m, ASHW if kind == 'ash' else CHARW, cv, R=r)
    for x in range(w):
        for y in range(h):
            if m[y, x] and hsh(x // 4, y, seed) < 0.16 and 1 < y < h - 2:
                cv.px(x, y, 'char1' if y > h / 2 else 'ash2')
    end_grain(cv, w - r * 0.62, h / 2.0, r * 0.62, r, kind)
    return cv


# ---------------------------------------------------------------- syrup
def syrup_bottle(h, seed=0):
    """A tall bottle of ash syrup: pale glass, the syrup amber with the old violet in its depths and a
    faint glow, a cork, a twist of string, a paper label with one rune."""
    w = max(6, int(round(h * 0.48)))
    w += (w % 2 == 0)
    neck = max(1, int(round(h * 0.11)))
    def prof(t):
        if t < 0.08:
            return w * 0.17
        if t < 0.3:
            return w * 0.17 + (t - 0.08) / 0.22 * w * 0.06
        if t < 0.42:
            return w * 0.23 + (t - 0.3) / 0.12 * w * 0.25
        return w * 0.48 - (0.0 if t < 0.93 else (t - 0.93) * w * 1.2)
    cv = SH.lathe_shade(w, h, prof, SYRUP, spec=0.0, amb=0.3)
    # glass: the shoulder and neck are empty glass, the rim pale
    fill = int(h * 0.38)
    for y in range(0, fill):
        for x in range(w):
            p = cv.get(x, y)
            if p[3]:
                u = (x + 0.5 - w / 2) / max(1, prof(y / (h - 1)))
                cv.px(x, y, 'mist5' if u < -0.3 else ('mist4' if u < 0.4 else 'mist2'))
    for x in range(w):
        if cv.get(x, fill)[3]:
            cv.px(x, fill, 'lamp5' if x < w // 2 else 'lamp4')      # the syrup's surface
    # cork
    cw = max(2, int(round(w * 0.36)))
    cx0 = (w - cw) // 2
    for y in range(0, max(1, int(h * 0.07))):
        for x in range(cx0, cx0 + cw):
            cv.px(x, y, 'ashsoil5' if x == cx0 else 'ashsoil4' if x < cx0 + cw - 1 else 'ashsoil2')
    # glass glint down the left, the violet depth at the bottom right
    gx = int(w * 0.28)
    for y in range(int(h * 0.48), int(h * 0.82)):
        cv.px(gx, y, 'mist6' if (y // 2) % 3 else 'lamp5')
    for y in range(int(h * 0.75), h - 1):
        for x in range(w // 2, w):
            if cv.get(x, y)[3] and (x + y) % 2 == 0:
                cv.shift(x, y, -1)
    # the label: a strip of paper with a rune
    if h >= 14:
        ly0, ly1 = int(h * 0.55), int(h * 0.72)
        for y in range(ly0, ly1):
            for x in range(1, w - 1):
                if cv.get(x, y)[3]:
                    cv.px(x, y, 'paper3' if x < w * 0.6 else 'paper2')
        if h >= 26:
            text(cv, w // 2 - 1, ly0 + max(0, (ly1 - ly0 - 5) // 2), 'S', 'ashsoil1')
        else:
            cv.px(w // 2, (ly0 + ly1) // 2, 'ashsoil1')
    # string under the cork
    sy = max(1, int(h * 0.09))
    for x in range(cx0 - 1, cx0 + cw + 1):
        if cv.get(x, sy)[3]:
            cv.px(x, sy, 'paper3' if x % 2 else 'paper1')
    return cv


def syrup_jar(h, seed=0):
    """A squat jar of ash syrup with a cloth over the mouth, tied with string."""
    w = max(7, int(round(h * 0.92)))
    def prof(t):
        if t < 0.18:
            return w * 0.36
        if t < 0.28:
            return w * 0.36 + (t - 0.18) / 0.1 * w * 0.1
        return w * 0.46 - max(0.0, t - 0.85) * w * 0.9
    cv = SH.lathe_shade(w, h, prof, SYRUP, amb=0.3)
    # the cloth cap: mistberry-dyed, gathered and tied
    ch = max(2, int(h * 0.26))
    for y in range(ch):
        hw = w * 0.42 if y >= ch // 2 else w * 0.38
        for x in range(int(w / 2 - hw), int(math.ceil(w / 2 + hw))):
            u = (x + 0.5 - w / 2) / hw
            c = 'mistberry4' if u < -0.3 else ('mistberry3' if u < 0.35 else 'mistberry2')
            if y == 0:
                c = 'mistberry4' if u < 0.2 else 'mistberry3'
            cv.px(x, y, c)
    for x in range(w):
        if cv.get(x, ch)[3]:
            cv.px(x, ch, 'paper3' if x % 2 else 'paper1')
    # ruffled skirt of the cloth
    for x in range(int(w * 0.1), int(w * 0.9)):
        if x % 3 != 1 and cv.get(x, ch + 1)[3]:
            cv.px(x, ch + 1, 'mistberry2' if x > w / 2 else 'mistberry3')
    gx = int(w * 0.25)
    for y in range(int(h * 0.45), int(h * 0.8)):
        if cv.get(gx, y)[3]:
            cv.px(gx, y, 'lamp5' if y % 3 else 'mist6')
    if h >= 18:
        text(cv, w // 2 - 1, int(h * 0.55), 'S', 'spirit1')
    return cv


# ---------------------------------------------------------------- mushrooms (invented species)
MUSHROOMS = {
    'lantern_cap': dict(cap=['lamp0', 'lamp1', 'lamp2', 'lamp3', 'lamp4', 'lamp5'], stem=ROOT, gill='lamp1', glow=True),
    'ghostgill': dict(cap=['silroot1', 'silroot2', 'silroot3', 'silroot4', 'silroot5'], stem=GLASS[2:], gill='mist2', glow=False),
    'ashpuff': dict(cap=['ash2', 'ash3', 'ash4', 'ash5', 'ash6', 'ash7'], stem=None, gill=None, glow=False),
    'violet_ear': dict(cap=SPIRIT, stem=None, gill='spirit1', glow=True),
}


def mushroom(h, kind='lantern_cap', seed=0, n=None):
    """A little cluster of one species, h px tall."""
    rng = random.Random(seed)
    sp = MUSHROOMS[kind]
    w = max(6, int(h * 1.15))
    cv = Canvas(w, h)
    if kind == 'ashpuff':
        balls = [(0.38, 0.62, 0.36), (0.72, 0.74, 0.25), (0.18, 0.82, 0.18)][:n or 3]
        for (fx, fy, fr) in balls:
            r = max(1.6, fr * h)
            m = _mask_ellipse(w, h, fx * w, fy * h, r * 1.05, r * 0.92)
            _paint(m, sp['cap'], cv, R=r)
            if r >= 4:           # the pore at the top, and a few warts
                cv.px(int(fx * w), int(fy * h - r * 0.7), 'ash2')
                cv.px(int(fx * w) - 1, int(fy * h - r * 0.35), 'ash7')
        return cv
    if kind == 'violet_ear':
        # shelf fungus: overlapping ear-shaped brackets, gills underneath
        ears = [(0.3, 0.35, 0.34), (0.62, 0.55, 0.3), (0.38, 0.78, 0.24)][:n or 3]
        for (fx, fy, fr) in ears:
            rx, ry = fr * w, fr * h * 0.55
            m = _mask_ellipse(w, h, fx * w, fy * h, rx, ry)
            m &= ~_mask_ellipse(w, h, fx * w - rx * 0.9, fy * h + ry * 0.2, rx * 0.35, ry * 0.7)
            _paint(m, sp['cap'], cv, R=max(1.5, ry))
            for x in range(w):              # the gill edge: a dark lip under each ear
                ys = np.nonzero(m[:, x])[0]
                if len(ys):
                    cv.px(x, ys[-1], 'spirit1')
                    if len(ys) > 3 and x % 2 == 0:
                        cv.px(x, ys[-1] - 1, 'spirit2')
            if rx >= 4:
                for k in range(int(rx * 0.8)):
                    cv.px(int(fx * w - rx * 0.5 + k), int(fy * h - ry * 0.5), 'spirit5' if k % 3 else 'spirit4')
        return cv
    stems = [(0.36, 1.0, 0.5), (0.72, 0.72, 0.36)] if n != 1 else [(0.5, 1.0, 0.6)]
    for (fx, sc, capw) in stems:
        sh = h * sc
        cx = fx * w
        cap_r = max(2.0, capw * w * 0.5)
        cap_h = max(2.0, sh * (0.42 if kind == 'lantern_cap' else 0.5))
        top = h - sh
        # stem
        sw = max(1, int(round(cap_r * 0.42)))
        for y in range(int(top + cap_h * 0.6), h):
            for x in range(int(cx - sw / 2), int(cx - sw / 2) + sw):
                stem = sp['stem']
                c = stem[min(len(stem) - 1, 3 if x <= cx - sw / 2 + 0.5 else 2)]
                if x >= int(cx - sw / 2) + sw - 1 and sw > 1:
                    c = stem[1]
                cv.px(x, y, c)
        # cap: a dome (lantern caps are taller bells)
        m = np.zeros((h, w), bool)
        yy, xx = np.mgrid[0:h, 0:w]
        if kind == 'lantern_cap':
            m |= (((xx + 0.5 - cx) / cap_r) ** 2 + ((yy + 0.5 - (top + cap_h)) / cap_h) ** 2 <= 1) & (yy + 0.5 <= top + cap_h)
        else:
            m |= (((xx + 0.5 - cx) / cap_r) ** 2 + ((yy + 0.5 - (top + cap_h * 0.9)) / (cap_h * 0.9)) ** 2 <= 1) & (yy + 0.5 <= top + cap_h * 0.95)
        _paint(m, sp['cap'], cv, R=max(1.5, cap_r * 0.7), amb=0.35)
        # gills: a dark band under the cap
        gy = int(top + cap_h)
        for x in range(int(cx - cap_r + 1), int(cx + cap_r)):
            if 0 <= gy < h:
                cv.px(x, gy, sp['gill'] if (x % 2 or kind != 'ghostgill') else sp['cap'][1])
        if kind == 'lantern_cap' and cap_r >= 3:           # the glowing spots
            cv.px(int(cx - cap_r * 0.35), int(top + cap_h * 0.45), 'lamp5')
            cv.px(int(cx + cap_r * 0.25), int(top + cap_h * 0.3), 'lamp5')
        if kind == 'ghostgill' and cap_r >= 3:             # see-through gill lines on the cap's rim
            for x in range(int(cx - cap_r + 1), int(cx + cap_r), 2):
                cv.px(x, gy - 1, 'mist3')
    return cv


# ---------------------------------------------------------------- the starting ingredients
def silence_root(w, h, seed=0):
    """A pale gnarled root, bone white with cold shadows, fine rootlets trailing from it."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    sc = K.Scene(w, h)
    K.set_origin(0, 0)
    # the main root: a fat knuckle tapering to a tail, bending
    pts = [(w * 0.16, -h * 0.36, 0), (w * 0.36, -h * 0.4, 0), (w * 0.58, -h * 0.5, 0), (w * 0.84, -h * 0.68, 0)]
    sp = K.spline(pts, 16)
    r0 = max(2.5, h * 0.3)
    for i in range(16):
        ra = r0 * (1 - i / 16 * 0.75) * (1 + 0.18 * math.sin(i * 1.3))
        rb = r0 * (1 - (i + 1) / 16 * 0.75) * (1 + 0.18 * math.sin((i + 1) * 1.3))
        K.tube(sc, tuple(sp[i]), tuple(sp[i + 1]), ra, rb, 1, _root_shade, u0=i * 2.0)
    cv = K.to_canvas(sc)
    # rootlets: thin hairs trailing down from the underside
    for k in range(max(3, w // 8)):
        t = (k + 0.5) / max(3, w // 8)
        p = sp[min(15, int(t * 15))]
        x, y = int(p[0]), int(-p[1] + r0 * (1 - t * 0.8) * 0.7)
        ln = int(h * rng.uniform(0.12, 0.28))
        for j in range(ln):
            xx = x + int(round(math.sin(j * 0.7 + k) * 0.8 + j * 0.25))
            if 0 <= y + j < h:
                cv.px(xx, y + j, 'silroot2' if j < ln - 1 else 'silroot1')
    # a twist of twine where it was tied
    tx = int(w * 0.32)
    for y in range(h):
        if cv.get(tx, y)[3] and cv.get(tx, y)[:3] != PAL['silroot1']:
            cv.px(tx, y, 'spirit2' if y % 2 else 'spirit3')
    return cv


def _root_shade(lam, s, u, r):
    val = np.clip(0.45 + 0.6 * lam, 0, 1)
    idx = np.clip(np.floor(val * 5.99), 0, 5).astype(int)
    ring = (np.mod(u, 7.0) < 1.0) & (r > 2)
    idx = np.where(ring, np.maximum(0, idx - 2), idx)
    return np.array([f'silroot{i}' for i in idx.ravel()], object).reshape(idx.shape)


def mistberry_cluster(w, h, seed=0, n=None):
    """Mistberries on a sprig: dusky blue-violet berries with a pale bloom, an ashen leaf."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    r = max(1.6, min(w, h) * 0.17)
    spots = [(0.42, 0.58), (0.66, 0.5), (0.54, 0.78), (0.28, 0.8), (0.78, 0.74), (0.4, 0.36)]
    spots = spots[:n or (6 if r >= 4 else 5)]
    # the stalk
    sx, sy = int(w * 0.55), int(h * 0.12)
    for (fx, fy) in spots:
        K_line(cv, sx, sy, int(fx * w), int(fy * h - r), 'ash3')
    for (fx, fy) in sorted(spots, key=lambda s_: s_[1]):
        m = _mask_ellipse(w, h, fx * w, fy * h, r, r)
        _paint(m, BERRY, cv, R=r, amb=0.3, spec=0.08 if r >= 3 else 0.0, spec_col='mistberry5')
        if r >= 3:
            cv.px(int(fx * w), int(fy * h + r * 0.55), 'mistberry0')        # the blossom end
            cv.px(int(fx * w - r * 0.45), int(fy * h - r * 0.4), 'mistberry5')
    leaf = clump_canvas('clump_b', 'ashleaf', 1) if w >= 40 else stamp_canvas('leaf_one', 'ashleaf', 1)
    cv.blit(leaf, int(w * 0.6), 0)
    return cv


def K_line(cv, x0, y0, x1, y1, c):
    cv.line(x0, y0, x1, y1, c)


# ---------------------------------------------------------------- carved goods
def carved_bowl(w, seed=0):
    """A bowl turned from ash, a ring of carved spirit marks inlaid violet round it."""
    h = max(5, int(w * 0.55))
    cv = Canvas(w, h)
    rim_h = max(2, int(h * 0.3))
    def prof(t):
        return w * 0.48 * math.sqrt(max(0.0, 1 - (t * 0.95) ** 2.2))
    body = SH.lathe_shade(w, h - rim_h // 2, prof, ASHW_LIT[1:], amb=0.3)
    cv.blit(body, 0, rim_h // 2)
    # the rim: an ellipse seen from above, the inside in shade
    for y in range(rim_h + 1):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2 - 0.3), (y + 0.5 - rim_h / 2) / (rim_h / 2 + 0.01)
            d = u * u + v * v
            if d <= 1.0:
                c = 'ash6' if d > 0.62 else ('ash3' if v < 0.2 else 'ash4')
                if d > 0.62 and v > 0 and u > 0:
                    c = 'ash5'
                cv.px(x, y, c)
    # carved band with violet inlay
    by = rim_h + max(1, int((h - rim_h) * 0.3))
    for x in range(2, w - 2, 3 if w < 30 else 4):
        cv.px(x, by, 'spirit2')
        if w >= 24:
            cv.px(x + 1, by, 'spirit3')
            cv.px(x, by + 1, 'char1')
    return cv


def spirit_charm(h, seed=0):
    """A little carved figure of a forest spirit: a round head with two violet eyes, a body like a
    seed, hung on a cord."""
    w = max(6, int(h * 0.62))
    cv = Canvas(w, h)
    head_r = w * 0.42
    hy = h * 0.36
    m = _mask_ellipse(w, h, w / 2, hy, head_r, head_r * 0.95)
    m |= _mask_ellipse(w, h, w / 2, h * 0.7, w * 0.36, h * 0.27)
    m[: max(1, int(h * 0.06)), :] = False
    _paint(m, ASHW_LIT[1:], cv, R=head_r)
    ey = int(hy + head_r * 0.05)
    for ex in (w / 2 - head_r * 0.42, w / 2 + head_r * 0.42):
        cv.px(int(ex), ey, 'spirit3')
        if h >= 24:
            cv.px(int(ex), ey + 1, 'spirit2')
            cv.px(int(ex) + 1, ey, 'spirit4' if ex < w / 2 else 'spirit2')
    if h >= 20:                                  # the carved spiral on the body
        K.spirit_spiral(cv, w // 2, int(h * 0.72), r=max(1.4, w * 0.16))
    for y in range(0, int(hy - head_r) + 1):     # the cord
        cv.px(w // 2, y, 'paper2')
    return cv


# ---------------------------------------------------------------- containers
def barrel(w, h, seed=0, content=None):
    """A stave barrel of ash, two rope hoops; open on top with syrup if content='syrup'."""
    def prof(t):
        return w * 0.5 * (0.86 + 0.14 * math.sin(math.pi * t))
    cv = SH.lathe_shade(w, h, prof, ASHW, amb=0.25)
    n = max(4, w // 4)
    for k in range(1, n):                         # the staves
        u = -1 + 2 * k / n
        for y in range(h):
            hw = prof(y / (h - 1))
            x = int(round(w / 2 + u * hw * 0.98))
            if cv.get(x, y)[3]:
                cv.shift(x, y, -1)
    for hy in (int(h * 0.2), int(h * 0.78)):      # hoops of rope
        for y in (hy, hy + 1):
            for x in range(w):
                if cv.get(x, y)[3]:
                    u = (x - w / 2) / (w / 2)
                    cv.px(x, y, 'paper3' if u < -0.2 else ('paper2' if u < 0.5 else 'paper1'))
    if content == 'syrup':
        rh = max(2, h // 7)
        for y in range(rh):
            for x in range(w):
                u, v = (x + 0.5 - w / 2) / (w / 2 - 0.5), (y + 0.5 - rh / 2) / (rh / 2)
                d = u * u + v * v
                if d <= 1:
                    cv.px(x, y, 'ash6' if d > 0.6 else ('lamp3' if u < 0 else 'spirit2'))
    else:
        rh = max(2, h // 7)
        for y in range(rh):
            for x in range(w):
                u, v = (x + 0.5 - w / 2) / (w / 2 - 0.5), (y + 0.5 - rh / 2) / (rh / 2)
                d = u * u + v * v
                if d <= 1:
                    cv.px(x, y, 'ash6' if d > 0.55 else ('ash4' if (x // 3) % 2 else 'ash5'))
    return cv


def crate(w, h, seed=0, fill=None):
    """A slatted ash crate; fill: a function(cv, x0, y0, w, h) that heaps its contents on top."""
    cv = Canvas(w, h)
    top = max(2, h // 5)
    body_y = top
    for y in range(body_y, h):
        for x in range(w):
            sl = (y - body_y) % max(3, h // 4)
            c = 'ash5' if sl == 0 else ('ash4' if sl < max(3, h // 4) - 1 else 'ash2')
            if x == 0:
                c = 'ash6'
            if x == w - 1:
                c = 'ash2'
            cv.px(x, y, c)
    for x in (1, w - 3):                         # corner battens
        for y in range(body_y, h):
            cv.px(x, y, 'ash6' if x == 1 else 'ash3')
            cv.px(x + 1, y, 'ash5' if x == 1 else 'ash2')
    K.WG.grain_pass(cv, 0, body_y, w, h, 'h', seed=seed + 1.0, board=max(3, h // 4), contrast=0.5, ramps=('ash',))
    # the open top: the far inner wall in shade
    for y in range(0, top):
        for x in range(1, w - 1):
            cv.px(x, y, 'ash2' if y < top - 1 else 'ash6')
    if fill:
        fill(cv, 1, 0, w - 2, top + 1)
    # a stencilled rune on the front
    if h >= 14 and w >= 14:
        text(cv, w // 2 - 1, body_y + (h - body_y) // 2 - 2, 'W', 'ash2')
    return cv


def sack(w, h, seed=0, ramp=None, fill=None):
    """A sack of rough cloth, tied at the neck or open with its contents showing."""
    ramp = ramp or ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
    cv = Canvas(w, h)
    m = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    m |= ((xx + 0.5 - w / 2) / (w * 0.48)) ** 2 + ((yy + 0.5 - h * 0.62) / (h * 0.4)) ** 2 <= 1
    m |= (np.abs(xx + 0.5 - w / 2) <= w * (0.3 + 0.12 * (yy / h))) & (yy >= h * 0.12) & (yy <= h * 0.7)
    _paint(m, ramp, cv, R=w * 0.4)
    # folds and the weave
    for y in range(h):
        for x in range(w):
            if m[y, x] and (x + y * 2) % 5 == 0 and y > h * 0.3:
                cv.shift(x, y, -1)
    if fill:
        fill(cv, int(w * 0.18), 0, int(w * 0.64), int(h * 0.28))
    return cv


def basket(w, h, seed=0, fill=None):
    """A woven basket of split ash, its rim lit, contents heaped by `fill`."""
    cv = Canvas(w, h)
    rim = max(2, h // 4)
    for y in range(rim, h):
        t = (y - rim) / max(1, h - rim - 1)
        hw = w / 2 - t * w * 0.08
        for x in range(int(w / 2 - hw), int(math.ceil(w / 2 + hw))):
            u = (x + 0.5 - w / 2) / hw
            weave = ((x // 2) + (y // 2)) % 2
            c = 'ashsoil4' if weave else 'ashsoil3'
            if u < -0.6:
                c = 'ashsoil5' if weave else 'ashsoil4'
            if u > 0.6:
                c = 'ashsoil2' if weave else 'ashsoil1'
            cv.px(x, y, c)
    if fill:
        fill(cv, 1, 0, w - 2, rim + 2)
    for x in range(w):
        cv.px(x, rim, 'ashsoil5' if x < w * 0.6 else 'ashsoil4')
        cv.px(x, rim + 1, 'ashsoil2')
    return cv


# fillers: heaps of goods on top of a container
def fill_berries(cv, x0, y0, w, h):
    r = max(1.0, min(2.2, h / 2.2))
    k = 0
    for row in range(3):
        for i in range(int(w / (r * 1.6))):
            cx = x0 + r + i * r * 1.6 + (row % 2) * r * 0.8
            cy = y0 + h - r - row * r * 0.9 - 0.5 * math.sin(i * 1.7)
            if cx > x0 + w - r:
                continue
            m = _mask_ellipse(cv.w, cv.h, cx, cy, r, r)
            _paint(m, BERRY, cv, R=max(1.0, r), amb=0.35)
            if r >= 1.5:
                cv.px(int(cx - r * 0.4), int(cy - r * 0.4), 'mistberry5')
            k += 1


def fill_roots(cv, x0, y0, w, h):
    for i in range(max(2, w // 5)):
        x = x0 + 1 + i * 5
        for k in range(h + 2):
            xx = x + int(round(math.sin(k * 0.8 + i) * 0.8))
            cv.px(xx, y0 + h - k, 'silroot4' if k % 3 else 'silroot5')
            cv.px(xx + 1, y0 + h - k, 'silroot2')


def fill_bark(cv, x0, y0, w, h):
    n = max(1, w // 10)
    for i in range(n):
        c = bark_curl(max(8, w // n + 3), max(4, h + 1), 'ash', i)
        cv.blit(c, x0 + i * (w // n) - 1, y0 + (i % 2))


def fill_mushrooms(kind):
    def f(cv, x0, y0, w, h):
        hh = max(6, h + 4)
        for i in range(max(1, w // max(6, int(hh * 1.0)))):
            m = mushroom(hh, kind, seed=i, n=1 if hh < 9 else None)
            cv.blit(m, x0 + i * int(hh * 0.95), y0 + h - hh + 1)
    return f


# ---------------------------------------------------------------- tools
def axe(h, seed=0):
    """A woodcutter's axe, head up: a curved ash haft lit on its left, an iron head with a flared bit,
    its sharpened edge bright."""
    w = max(9, int(h * 0.62))
    cv = Canvas(w, h)
    hx = int(w * 0.32)
    for y in range(int(h * 0.08), h):
        t = y / h
        x = hx + int(round(0.8 * math.sin(t * 2.6)))
        cv.px(x, y, 'ashsoil5')
        cv.px(x + 1, y, 'ashsoil3')
        if h >= 30:
            cv.px(x + 2, y, 'ashsoil2')
    cv.px(hx, h - 1, 'ashsoil3'); cv.px(hx + 1, h - 1, 'ashsoil2')      # the knob
    hh = max(5, int(h * 0.3))
    for y in range(hh):
        t = y / max(1, hh - 1)
        flare = 1.0 - 4 * (t - 0.5) ** 2 * 0.0
        bit = w - 1 - hx - 1
        neck = int(round(bit * 0.45))
        # the head widens from the eye toward the bit; top and bottom edges curve out
        reach = neck + int(round((bit - neck) * (0.55 + 0.45 * math.sin(math.pi * t) ** 0.4)))
        if t < 0.15 or t > 0.85:
            reach = int(bit * (0.7 if (t < 0.08 or t > 0.92) else 0.9))
        for x in range(hx - 1, hx + 1 + reach):
            u = (x - hx) / max(1, reach)
            c = 'ash3' if u < 0.5 else 'ash4'
            if u > 0.78:
                c = 'ash6'
            if u > 0.92:
                c = 'ash7'
            if y == 0 or (t < 0.2 and u < 0.6):
                c = 'ash5' if u < 0.92 else 'ash7'
            if y == hh - 1:
                c = 'ash2' if u < 0.92 else 'ash5'
            if x <= hx:
                c = 'ash2' if y > 0 else 'ash4'                     # the poll
            cv.px(x, y, c)
    return cv


def saw(w, seed=0):
    """A bow saw: a bent ash bow, the blade below it with its teeth."""
    h = max(5, int(w * 0.42))
    cv = Canvas(w, h)
    for x in range(1, w - 1):
        t = x / (w - 1)
        y = int(round((h - 3) * (1 - math.sin(math.pi * t) ** 0.8)))
        cv.px(x, y, 'ashsoil5')
        cv.px(x, y + 1, 'ashsoil3')
    by = h - 2
    for x in range(1, w - 1):
        cv.px(x, by, 'ash6')
        cv.px(x, by + 1, 'ash3' if x % 2 else 'ash2')
    for x in (1, w - 2):
        for y in range(by - 2, by + 1):
            cv.px(x, y, 'ashsoil4')
    return cv


def drawknife(w, seed=0):
    """A drawknife for peeling bark: a long curved blade between two upright handles."""
    h = max(5, int(w * 0.4))
    cv = Canvas(w, h)
    for x in range(2, w - 2):
        t = x / (w - 1)
        y = int(h * 0.55 + 1.2 * math.sin(math.pi * t))
        cv.px(x, y, 'ash6')
        cv.px(x, y + 1, 'ash3')
    for x in (1, w - 2):
        for y in range(0, int(h * 0.62)):
            cv.px(x, y, 'ashsoil5' if x == 1 else 'ashsoil4')
            cv.px(x + (1 if x == 1 else -1), y, 'ashsoil3')
    return cv


def bucket(w, h, fill='syrup', seed=0):
    """A wooden bucket of staves with a rope bail; syrup catching the light inside."""
    def prof(t):
        return w * 0.5 * (0.84 + 0.16 * (1 - t))
    body = SH.lathe_shade(w, h, prof, ASHW, amb=0.25)
    cv = Canvas(w, h)
    cv.blit(body, 0, 0)
    for k in range(1, max(3, w // 3)):
        x = int(w * k / max(3, w // 3))
        for y in range(h):
            if cv.get(x, y)[3]:
                cv.shift(x, y, -1)
    for y in (int(h * 0.3), int(h * 0.75)):
        for x in range(w):
            if cv.get(x, y)[3]:
                cv.px(x, y, 'paper3' if x < w / 2 else 'paper1')
    rh = max(2, h // 5)
    for y in range(rh):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2 - 0.5), (y + 0.5 - rh / 2) / (rh / 2)
            d = u * u + v * v
            if d <= 1:
                cv.px(x, y, 'ash6' if d > 0.55 else ('lamp3' if u < -0.1 else 'spirit2') if fill == 'syrup' else 'ash3')
    return cv


# ---------------------------------------------------------------- the yard's big things
def woodpile(w, h, seed=0, roof=True):
    """Cut ash rounds stacked end-on between two stakes, under a little lean-to of bark shingles."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    roof_h = max(6, h // 5) if roof else 0
    pile_top = roof_h + 2
    # stakes
    for sx in (1, w - 4):
        for y in range(roof_h, h):
            cv.px(sx, y, 'ash5'); cv.px(sx + 1, y, 'ash4'); cv.px(sx + 2, y, 'ash2')
    # rounds, bottom row first, each row offset; radii vary
    y = h - 1
    row = 0
    while y > pile_top + 3:
        r = 4.2 + (row % 2) * 0.6
        x = 4 + (row % 2) * r
        while x < w - 5 - r * 0.5:
            rr = r * rng.uniform(0.82, 1.08)
            kind = 'ash' if rng.random() > 0.08 else 'char'
            end_grain(cv, x + rr, y - rr, rr, rr, kind, crack=rng.random() < 0.5)
            x += rr * 2 + 0.2
        y -= int(r * 1.75)
        row += 1
    # a few split wedges laid across the top
    for k in range(3):
        split_end(cv, 10 + k * (w - 20) / 3 + 6, pile_top + 4, 4.0, -1.57 + (k - 1) * 0.5, 1.7)
    if roof:
        for yy in range(roof_h):
            t = yy / max(1, roof_h - 1)
            for x in range(-1, w + 1):
                # bark shingles in courses, lit on their butts
                course = yy // 2
                k = (x + course * 3) % 6
                c = 'ashsoil4' if yy % 2 == 1 else 'ashsoil3'
                if k == 0:
                    c = 'ashsoil1'
                if yy == roof_h - 1:
                    c = 'ashsoil5' if k else 'ashsoil2'
                cv.px(x, yy, c)
        for x in range(0, w, 7):
            stamp(cv, 'moss_b', x + int(hsh(x, seed) * 3), 1, ramp='ashleaf', shift=0)
    return cv


def sawhorse(w, h, seed=0):
    """A sawhorse of crossed ash poles with a log across it, sawn halfway; the saw left in the cut,
    a heap of sawdust under it."""
    cv = Canvas(w, h)
    lg_h = max(8, h // 3)
    top = h - lg_h - int(h * 0.42)
    # the legs: two crossed pairs, the far pair darker
    for (lx, dark) in ((int(w * 0.22), 1), (int(w * 0.72), 0)):
        for sgn in (-1, 1):
            x0, y0 = lx - sgn * int(w * 0.12), h - 1
            x1, y1 = lx + sgn * int(w * 0.07), top + lg_h // 2
            cv.line(x0, y0, x1, y1, 'ash4' if not dark else 'ash3')
            cv.line(x0 + 1, y0, x1 + 1, y1, 'ash2' if not dark else 'ash1')
    # sawdust heap
    for y in range(h - 3, h):
        for x in range(int(w * 0.42), int(w * 0.62)):
            if abs(x - w * 0.52) < (y - (h - 4)) * 3:
                cv.px(x, y, 'ashsoil6' if (x + y) % 3 else 'ashsoil5')
    # the log
    lg = log_round(w - 2, lg_h, 'ash', seed)
    cv.blit(lg, 1, top)
    # the cut: a dark slot halfway through, the saw's blade in it and its bow above
    cx = int(w * 0.52)
    for y in range(top, top + lg_h // 2 + 1):
        cv.px(cx, y, 'char0')
        cv.px(cx + 1, y, 'ash7' if y == top + lg_h // 2 else 'ash6')
    bw = max(10, int(w * 0.36))
    s = saw(bw, seed)
    cv.blit(s, cx - bw // 2 + 1, top - s.h + lg_h // 2 - 1)
    return cv


def chopping_block(w, h, seed=0):
    """A big ash stump of a block, its top a disc of rings and cracks, the axe sunk in it; split
    wedges and chips round its foot."""
    cv = Canvas(w, h)
    bw = int(w * 0.62)
    bx0 = (w - bw) // 2
    top_ry = max(3, int(bw * 0.24))
    body_top = int(h * 0.42)
    # the block's side: bark, fissured
    m = np.zeros((h, w), bool)
    for y in range(body_top, h - 1):
        flare = 1.0 + 0.12 * max(0, (y - (h - 6)) / 5.0)
        hw = bw / 2 * flare
        for x in range(int(w / 2 - hw), int(math.ceil(w / 2 + hw))):
            m[y, x] = True
    _paint(m, ['ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6'], cv, R=bw / 2)
    for y in range(body_top, h - 1):
        for x in range(w):
            if m[y, x] and hsh(x // 2, y // 3, seed) < 0.16:
                cv.px(x, y, 'ash2' if x < w / 2 else 'char2')
    # the top: end grain, an ellipse seen from above
    end_grain(cv, w / 2, body_top, bw / 2, top_ry, 'ash', crack=True)
    for k in range(int(bw * 0.3)):                  # chop marks
        cv.px(int(w / 2 - bw * 0.25 + k), int(body_top - top_ry * 0.2 + (k % 3 == 0)), 'ash4')
    # the axe sunk in the block, haft up and back
    ax = axe(int(h * 0.75), seed)
    # turned so the bit goes into the wood: flip it upside down
    ax.a = ax.a[::-1, :].copy()
    cv.blit(ax, int(w / 2 - ax.w * 0.3), body_top - ax.h + int(ax.h * 0.28))
    # split wedges and chips round the foot
    split_end(cv, w * 0.12 + 3, h - 4, 3.5, -2.2, 1.6)
    split_end(cv, w * 0.86, h - 3, 3.0, -0.9, 1.5)
    for (fx, fy) in ((0.2, 0.96), (0.32, 0.99), (0.72, 0.97), (0.9, 0.93), (0.08, 0.9)):
        cv.px(int(fx * w), int(fy * h) - 1, 'ash6')
        cv.px(int(fx * w) + 1, int(fy * h) - 1, 'ash4')
    return cv


def kettle(w, seed=0):
    """A black iron kettle for boiling down the sap: a round belly, a lid, a bail."""
    h = int(w * 0.8)
    def prof(t):
        if t < 0.12:
            return w * 0.3
        return w * 0.49 * math.sin(math.pi * (0.18 + 0.82 * (t - 0.12) / 0.88)) ** 0.5
    cv = SH.lathe_shade(w, h, prof, IRON, amb=0.22, spec=0.06, spec_col='ash6')
    for x in range(int(w * 0.2), int(w * 0.8)):        # the lid's rim
        cv.px(x, int(h * 0.12), 'ash3')
    cv.px(w // 2, 0, 'ash3'); cv.px(w // 2, 1, 'char2')
    # a dribble of syrup down the side
    for y in range(int(h * 0.15), int(h * 0.42)):
        cv.px(int(w * 0.7), y, 'lamp2' if y % 3 else 'spirit2')
    return cv


def tripod_fire(w, h, seed=0):
    """Three poles lashed at the top over a ring of stones; the kettle hangs from them (drawn apart,
    it boils), the fire itself is animated."""
    cv = Canvas(w, h)
    apex = (w // 2, 2)
    for (bx, c1, c2) in ((2, 'ash5', 'ash3'), (w - 3, 'ash4', 'ash2'), (w // 2 + 4, 'ash3', 'ash1')):
        cv.line(apex[0], apex[1], bx, h - 3, c1)
        cv.line(apex[0] + 1, apex[1], bx + 1, h - 3, c2)
    for k in range(4):                                  # rope at the apex
        cv.px(apex[0] - 1 + k % 3, apex[1] + 1 + k // 2, 'paper3' if k % 2 else 'paper1')
    # the stone ring
    ring = [(0.14, 0.9), (0.3, 0.96), (0.5, 0.98), (0.7, 0.96), (0.86, 0.9), (0.32, 0.84), (0.68, 0.84)]
    rng = random.Random(seed)
    for (fx, fy) in ring:
        s = Canvas(7, 5)
        CT_rock(s, rng, 0, 0, 6, 4)
        cv.blit(s, int(fx * w) - 3, int(fy * h) - 3)
    # charred logs in the pit
    for k in range(3):
        cv.line(int(w * 0.38) + k * 3, h - 4, int(w * 0.48) + k * 3, h - 7, 'char1')
        cv.line(int(w * 0.38) + k * 3, h - 3, int(w * 0.48) + k * 3, h - 6, 'char2')
    return cv


def CT_rock(cv, rng, x, y, w, h):
    import counter as CT
    CT._rock(cv, rng, x, y, w, h, CT.STONE)


def sign_board(w, h, words='WOOD', seed=0):
    """The hut's sign: a slab of ash with a live edge, the runes carved in and darkened, an axe and a
    leaf cut beside them, a violet inlay dot at each end."""
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            edge = (y == 0 and hsh(x // 2, seed) < 0.5) or (y == h - 1 and hsh(x // 3, seed, 2) < 0.4)
            if (x in (0, w - 1)) and (y in (0, h - 1)):
                continue
            c = 'ash6' if y < 2 else ('ash5' if y < h - 2 else 'ash3')
            if x == 0:
                c = 'ash6'
            if x == w - 1:
                c = 'ash3'
            if edge:
                c = 'char2' if y > 0 else 'ash4'              # the live edge: bark left on
            cv.px(x, y, c)
    K.WG.grain_pass(cv, 1, 1, w - 1, h - 1, 'h', seed=seed + 5.0, board=max(2, h - 2), contrast=0.5, ramps=('ash',))
    tw_ = len(words) * 4 - 1
    tx, ty = (w - tw_) // 2, (h - 5) // 2
    text(cv, tx, ty, words, 'char1')
    for gx in range(tw_):                                     # carved: the lit lower lip of each groove
        for gy in range(5):
            if cv.get(tx + gx, ty + gy)[:3] == PAL['char1'] and cv.get(tx + gx, ty + gy + 1)[:3] != PAL['char1']:
                cv.px(tx + gx, ty + gy + 1, 'ash7')
    for x in (2, w - 3):
        cv.px(x, h // 2, 'spirit3')
        cv.px(x, h // 2 - 1, 'spirit2')
    return cv


def lantern(h, lit=1.0, seed=0):
    """A hanging lantern: an ash frame round panes of oiled paper glowing with the flame inside."""
    w = max(5, int(h * 0.62))
    w += (w % 2 == 0)
    cv = Canvas(w, h)
    cap = max(1, h // 6)
    for y in range(h):
        for x in range(w):
            if y < cap or y >= h - cap:
                cv.px(x, y, 'char2' if x > 0 else 'ash3')
                continue
            if x in (0, w - 1):
                cv.px(x, y, 'ash3' if x == 0 else 'char2')
                continue
            u = abs(x - (w - 1) / 2) / ((w - 1) / 2)
            v = abs(y - h / 2) / (h / 2)
            g = (1 - u) * (1 - v * 0.8) * lit
            c = 'lamp5' if g > 0.62 else ('lamp4' if g > 0.38 else ('lamp3' if g > 0.18 else 'lamp2'))
            cv.px(x, y, c)
    for y in range(cap, h - cap):                         # the middle bar of the frame
        if (y - cap) == (h - 2 * cap) // 2:
            for x in range(w):
                cv.px(x, y, 'char2')
    cv.px(w // 2, 0, 'ash4')
    return cv
