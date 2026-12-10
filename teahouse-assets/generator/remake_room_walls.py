"""The back walls of the remade rooms, painted flat (they face you) into a kit.Paint of one room
(room-local coordinates, 640 x 360):

  plank_wall()   rooms 1-3: vertical lacquered boards. Every board is its own piece of wood: a dark
                 gap at its left seam, a lit bevel on its left edge, a shaded right edge, the grain
                 faint under the lacquer. Faded tops, mismatched replacement boards (bare wood, a
                 newer red), peeled lacquer showing silvered wood with the paint's lit lip, rain run
                 down from the girder with tide lines, rusty nails, knot holes, a board nailed over
                 a hole, a broken foot.
  brick_wall()   behind the cook-room furnace: bricks with a lit top-left and shaded bottom-right,
                 recessed mortar, spalled faces, and the soot plume of years of cooking.
  rail(), wainscot(), baseboard()   the jade rail, three courses of boards below it, the skirting.
  plaster_wall() the bedroom: mud plaster with posts, tie rail and a cedar wainscot.
  plaster_age()  the bedroom plaster's mottling, soot, stains, cracks and fallen patches with lath.
"""
import math
import numpy as np
import woodgrain as WG
from remake_room_kit import Paint, grid, bayer, blob, fbm, vnoise, hashf, sh, grow, shrink
from layout import SW, SH, WALL_TOP, RAIL, WAINS, BASE, FLOOR

YY, XX = grid()


def _rect(x0, y0, x1, y1):
    return (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)


def _grain(u, v, seed, width, ring=3.2, knots=True):
    return WG.levels(u, v, seed, width, ring=ring, knots=knots)


# ---------------------------------------------------------------- planks
def plank_spans(rng, x0, x1):
    spans, x = [], x0
    while x < x1:
        w = rng.choice((14, 15, 16, 17, 17, 18, 19, 20))
        if x1 - (x + w) < 9:
            w = x1 - x
        r = rng.random()
        if r < 0.06:
            kind = ('wood', 3, 'bare')               # an unpainted replacement board
        elif r < 0.11:
            kind = ('red', 3, 'new')                 # a newer board, the lacquer still bright
        elif r < 0.30:
            kind = ('red', 1, 'dark')
        else:
            kind = ('red', 2, 'old')
        spans.append((x, w, kind))
        x += w
    return spans


def plank_wall(P, rng, x0, x1, y0, y1, seed=0.0, spans=None):
    """Vertical boards from (x0, y0) to (x1, y1). Returns the spans [(x, w, kind)]."""
    spans = spans or plank_spans(rng, x0, x1)
    for n, (x, w, (ramp, base, kind)) in enumerate(spans):
        m = _rect(x, y0, x + w, y1)
        P.fill(m, ramp, base)
        sd = seed + n * 3.7
        lv = _grain(YY + n * 97.0, XX - x, sd, w, ring=3.6)
        if kind == 'bare':
            P.add(m, np.clip(lv, -2, 1))
        else:                                           # grain only faintly through the lacquer
            P.add(m & (lv <= -2), -1)
            P.add(m & (lv == 1) & (hashf(np.floor(YY / 7), x) < 0.5), 1)
        if kind in ('old', 'dark') and rng.random() < 0.42:       # sun-faded from the top
            fade = y0 + rng.randint(26, 80)
            t = (fade + 4 - YY) / 8.0
            P.add(m & ((YY < fade - 4) | ((YY < fade + 4) & (bayer(SH, SW) < t))), 1)
        # bevels: a dark gap at the left seam, a lit left arris, a shaded right edge
        P.fill(m & (XX == x), ramp, 0)
        P.add(m & (XX == x + 1), 1)
        P.add(m & (XX == x + w - 1), -1)
        if kind == 'new' or kind == 'bare':             # a newer board stands proud: crisper edges
            P.add(m & (XX == x + 2) & (YY % 5 != 0), 1 if kind == 'new' else 0)
    return spans


def _peel(P, rng, x, y, w, h, ramp_under='paper', clip=None):
    """Lacquer flaked off a board in ragged strips along the grain, showing silvered wood: the
    paint's edge throws a shadow into the top-left of each bare patch, and its broken edge catches
    the light along the bottom-right. Returns the bare mask."""
    sd = rng.uniform(0, 100)
    ex = ((XX - x - w / 2) / (w / 2)) ** 2 + ((YY - y - h / 2) / (h / 2)) ** 2
    n = 0.6 * vnoise(XX / 2.2, YY / 9.0, sd) + 0.4 * vnoise(XX / 1.3, YY / 3.0, sd + 3)
    m = (n > 0.3 + 0.42 * ex) & (ex < 1)
    if clip is not None:
        m &= clip
    m = shrink(grow(m)) & (grow(m) if clip is None else clip)   # close pinholes
    nb = sh(m, 1, 0).astype(int) + sh(m, -1, 0) + sh(m, 0, 1) + sh(m, 0, -1)
    m &= nb >= 2                                            # drop lone specks and hairs
    if not m.any():
        return m
    P.fill(m, ramp_under, 0 if ramp_under == 'paper' else 3)
    lv = _grain(YY * 1.0, XX * 1.0, x * 0.3, 6, ring=2.6, knots=False)
    P.add(m & (lv >= 1) & (hashf(np.floor(YY / 3), XX) < 0.6), 1)
    P.fill(m & ((lv <= -2)), 'wood', 2)
    P.fill(m & (~sh(m, 1, 0) | ~sh(m, 0, 1)), 'wood', 1)   # shadow under the paint's edge
    rim = (sh(m, -1, 0) | sh(m, 0, -1)) & ~m               # the paint's broken edge, lit
    if clip is not None:
        rim &= clip
    P.add(rim, 1)
    ys, xs = np.nonzero(rim & (YY > y + h * 0.5))
    for _ in range(2):                                      # flakes lifting off
        if len(ys):
            i = rng.randrange(len(ys))
            P.add((XX == xs[i]) & (YY == ys[i]), 1)
    return m


def _streak(P, rng, x, y0, length, w=4, clip=None):
    """Rain run down from the girder: a darker band, ending in a tide line."""
    off = 0.0
    m = np.zeros((SH, SW), bool)
    tide = np.zeros((SH, SW), bool)
    for k in range(length):
        off += rng.uniform(-0.25, 0.25)
        t = k / length
        ww = w if t < 0.7 else max(1, int(round(w * (1 - (t - 0.7) / 0.3))))
        xa = int(round(x + off))
        if 0 <= y0 + k < SH:
            m[y0 + k, max(0, xa):min(SW, xa + ww)] = True
    ys, xs = np.nonzero(m)
    if len(ys):
        bot = np.zeros(SW, int)
        for yv, xv in zip(ys, xs):
            bot[xv] = max(bot[xv], yv)
        for xv in np.nonzero(bot)[0]:
            if bot[xv] + 1 < SH:
                tide[bot[xv] + 1, xv] = True
    if clip is not None:
        m &= clip
        tide &= clip
    P.add(m, -1)
    P.add(tide, -1)
    return m


def nail(P, x, y, rust=0):
    """A nail head (2 px, lit above-left) and maybe a rust run below it."""
    P.fill((XX == x) & (YY == y), 'stone', 2)
    P.fill((XX == x + 1) & (YY == y), 'stone', 0)
    P.fill((XX == x) & (YY == y - 1), 'stone', 3) if rust >= 0 else None
    if rust > 0:
        P.fill((XX == x) & (YY > y) & (YY <= y + rust), 'copper', 1)
        P.fill((XX == x + 1) & (YY > y) & (YY <= y + rust // 2), 'copper', 0)


def plank_age(P, rng, spans, y0, y1, plank_clip, holes=1, patch=True, seed=0):
    """Years on a lacquered board wall."""
    painted = [(x, w, k) for (x, w, k) in spans if k[2] != 'bare']
    # peeled lacquer, mostly low down and on the older boards
    for _ in range(max(2, len(spans) // 5)):
        x, w, k = rng.choice(painted)
        pw, ph = rng.randint(10, 18), rng.randint(24, 60)
        py = rng.randint(y0 + 14, y1 - ph - 4) if rng.random() < 0.35 else rng.randint(y1 - 76, y1 - ph - 2)
        _peel(P, rng, x + rng.randint(-3, max(-2, w - pw + 3)), py, pw, ph,
              clip=plank_clip & _rect(x + 2, y0, x + w + (6 if rng.random() < 0.4 else 0), y1))
    # rain run off the girder
    for _ in range(max(2, len(spans) // 6)):
        x, w, k = rng.choice(spans)
        _streak(P, rng, x + rng.randint(2, max(2, w - 6)), y0, rng.randint(22, 90), rng.randint(2, 5), plank_clip)
    # nails at the hidden rails behind, rust under some
    for (x, w, k) in spans:
        for ny in (y0 + 7, y1 - 9):
            if rng.random() < 0.85:
                nail(P, x + w // 2 - 1 + rng.choice((-1, 0, 0, 1)), ny, rust=rng.choice((0, 0, 0, 2, 3, 5)))
    # knot holes
    for _ in range(len(spans) // 8):
        x, w, k = rng.choice(spans)
        kx, ky = x + rng.randint(4, max(4, w - 5)), rng.randint(y0 + 20, y1 - 20)
        hole = ((XX - kx) / 1.6) ** 2 + ((YY - ky) / 2.4) ** 2 <= 1
        P.add(grow(hole) & ~hole & (YY < ky), -1)
        P.add(grow(hole) & ~hole & (YY > ky), 1)
        P.fill(hole, 'ink', 0)
    # broken foot of a board: splintered top edge, the dark cavity behind
    for _ in range(holes):
        x, w, k = rng.choice(spans[1:-1])
        top = y1 - rng.randint(13, 20)
        cav = np.zeros((SH, SW), bool)
        for i in range(2, w - 1):
            t = top + int(5 * hashf(i, x)) + (0 if i % 3 else -3 * (hashf(i, x, 2.0) > 0.5))
            cav[t:y1, x + i] = True
        cav[y1 - 2:y1, x + 1:x + w] = True
        P.fill(cav, 'ink', 0)
        tips = cav & ~sh(cav, 1, 0)
        P.fill(sh(tips, -1, 0) & ~cav & _rect(x, y0, x + w, y1), 'wood', 4)   # splintered ends, lit
        P.fill(tips, 'wood', 1)
        P.fill(cav & (YY > y1 - 7) & ((XX - x) % 5 == 2), 'wood', 0)          # a batten behind
        P.fill(cav & (YY == y1 - 5) & ((XX - x) % 5 != 2), 'wood', 1)
    # a short board nailed across an old hole
    if patch:
        x0 = spans[len(spans) // 3][0] + rng.randint(-6, 6)
        bw, by = rng.randint(46, 62), rng.randint(y0 + 50, y1 - 44)
        b = _rect(x0, by, x0 + bw, by + 8) & ~((YY == by) & ((XX == x0) | (XX == x0 + bw - 1)))
        sh_ = (_rect(x0 + 1, by + 8, x0 + bw + 1, by + 10) | _rect(x0 + bw, by + 1, x0 + bw + 2, by + 10)) & plank_clip
        P.add(sh_, -1)
        P.fill(b, 'wood', 3)
        P.add(b, np.clip(_grain(XX * 1.0, YY - by, 5.1 + seed, 8, ring=2.8), -2, 1))
        P.fill(b & (YY == by), 'wood', 4)
        P.fill(b & (YY == by + 1), 'wood', 4)
        P.fill(b & (YY == by + 7), 'wood', 1)
        P.fill(b & (XX == x0 + bw - 1), 'wood', 2)
        P.fill(b & (XX == x0), 'wood', 4)
        for nx in (x0 + 3, x0 + bw - 5):
            nail(P, nx, by + 3, rust=3)


# ---------------------------------------------------------------- rail, wainscot, skirting
def rail(P, rng, x0, x1, y0=RAIL[0], y1=RAIL[1]):
    """The jade rail: its lit top arris, the face with a bead, the shaded underside and the shadow
    it throws. Worn through to the wood on the arris, chipped on the face."""
    m = _rect(x0, y0, x1, y1)
    P.fill(m, 'jade', 2)
    P.fill(m & (YY == y0), 'jade', 4)
    P.fill(m & (YY == y0 + 1), 'jade', 3)
    P.fill(m & (YY == y0 + 3), 'jade', 3)                  # a bead along the face
    P.fill(m & (YY == y0 + 4), 'jade', 1)
    P.fill(m & (YY == y1 - 1), 'jade', 0)
    # worn arris: bare wood showing along the top edge in runs
    x = x0 + rng.randint(4, 30)
    while x < x1 - 8:
        ln = rng.randint(3, 14)
        P.fill(_rect(x, y0, min(x1, x + ln), y0 + 1), 'wood', 4)
        P.fill(_rect(x + 1, y0 + 1, min(x1, x + ln - 1), y0 + 2), 'wood', 3)
        x += ln + rng.randint(20, 80)
    # chips in the face
    x = x0 + rng.randint(10, 60)
    while x < x1 - 10:
        cw = rng.randint(3, 8)
        c = _rect(x, y0 + 2, x + cw, y1 - 1) & (hashf(XX, YY, 3.0) < 0.85)
        c &= ~((XX == x) & (YY == y1 - 2)) & ~((XX == x + cw - 1) & (YY == y0 + 2))
        P.fill(c, 'wood', 2)
        P.fill(c & ~sh(c, 1, 0), 'wood', 1)
        P.fill((sh(c, -1, 0) | sh(c, 0, -1)) & ~c & m, 'jade', 3)
        x += cw + rng.randint(40, 130)


def wainscot(P, rng, x0, x1, y0=WAINS[0], y1=WAINS[1], seed=0.0, gone=True):
    """Three courses of horizontal boards, staggered joints, nails, rot and scuffs at the foot."""
    rows = [(y0, y0 + 17), (y0 + 17, y0 + 35), (y0 + 35, y1)]
    for ri_, (ra, rb) in enumerate(rows):
        x = x0 - rng.randint(0, 90)
        seg = 0
        while x < x1:
            ln = rng.randint(70, 170)
            sa, sb = max(x0, x), min(x1, x + ln)
            m = _rect(sa, ra, sb, rb)
            base = rng.choice((2, 2, 2, 3, 1))
            P.fill(m, 'wood', base)
            lv = _grain(XX + seg * 61.0 + ri_ * 400, YY - ra, seed + ri_ * 3.1 + seg * 1.3, rb - ra, ring=3.0)
            P.add(m, np.clip(lv, -2, 1))
            P.fill(m & (YY == ra), 'wood', base + 1)                  # lit top bevel
            P.fill(m & (YY == ra + 1) & (hashf(XX, 2.0) < 0.6), 'wood', base + 1)
            P.fill(m & (YY == rb - 1), 'wood', max(0, base - 1))
            if x > x0:                                                # end joint
                P.fill(m & (XX == sa), 'wood', 0)
                P.fill(m & (XX == sa + 1), 'wood', base + 1)
                if rng.random() < 0.8:
                    nail(P, sa + 3, ra + (rb - ra) // 2, rust=rng.choice((0, 2)))
            x += ln
            seg += 1
        P.fill(_rect(x0, rb - 1, x1, rb) if ri_ < 2 else np.zeros((SH, SW), bool), 'wood', 0)
    # shadow the rail throws
    P.add(_rect(x0, y0, x1, y0 + 1), -2)
    P.add(_rect(x0, y0 + 1, x1, y0 + 2), -1)
    # rot and damp creeping up from the floor: a ragged, darker band
    n = vnoise(XX / 9.0, 0.0, seed + 4.0) * 5 + vnoise(XX / 3.0, 1.0, seed + 5.0) * 2
    rot = _rect(x0, y1 - 9, x1, y1) & (YY > y1 - 2 - n)
    P.add(rot, -1)
    P.add(rot & (YY > y1 - 1 - n * 0.4), -1)
    # scuffs on the bottom course (feet, a broom)
    for _ in range((x1 - x0) // 45):
        sx, sy = rng.randint(x0 + 4, x1 - 12), rng.randint(rows[2][0] + 4, y1 - 5)
        ln = rng.randint(2, 7)
        P.add(_rect(sx, sy, sx + ln, sy + 1), 1)
        P.add(_rect(sx + 1, sy + 1, sx + ln + 1, sy + 2), -1)
    # water marks: a pale blotch with a dark tide edge
    for _ in range(max(1, (x1 - x0) // 200)):
        cx, cy = rng.randint(x0 + 30, x1 - 30), rng.randint(y0 + 10, y1 - 14)
        rx, ry = rng.randint(10, 20), rng.randint(5, 8)
        d = ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 + 0.25 * vnoise(XX / 4.0, YY / 4.0, cx * 0.1)
        P.add((d < 0.75) & _rect(x0, y0 + 2, x1, y1), -1)
        P.add((d >= 0.75) & (d < 0.95) & _rect(x0, y0 + 2, x1, y1) & (YY >= cy), -1)
    if gone:                                       # a board broken out of the middle course
        gx = rng.randint(x0 + 60, x1 - 100)
        gw = rng.randint(22, 38)
        ra, rb = rows[1]
        jagl = [rng.randint(0, 3) for _ in range(rb - ra)]
        hole = np.zeros((SH, SW), bool)
        for i, yv in enumerate(range(ra + 1, rb - 1)):
            hole[yv, gx + jagl[i]:gx + gw - jagl[-1 - i]] = True
        P.fill(hole, 'ink', 0)
        P.fill(hole & ~sh(hole, -1, 0), 'wood', 1)                    # lit lower lip of the board below
        P.fill(hole & (XX >= gx + gw // 2 - 2) & (XX < gx + gw // 2 + 2) & (YY > ra + 2), 'wood', 0)  # stud
        P.fill(hole & (XX == gx + gw // 2 - 2) & (YY > ra + 2), 'wood', 1)
    return rows


def baseboard(P, rng, x0, x1, y0=BASE[0], y1=BASE[1], seed=0.0, ramp='wood'):
    m = _rect(x0, y0, x1, y1)
    P.fill(m, ramp, 2)
    lv = _grain(XX * 1.0, YY - y0, seed + 2.0, y1 - y0, ring=3.0)
    P.add(m, np.clip(lv, -1, 1))
    P.fill(m & (YY == y0), ramp, 4)
    P.fill(m & (YY == y0 + 1), ramp, 3)
    P.fill(m & (YY == y1 - 1), ramp, 0)
    # kicked dents
    for _ in range((x1 - x0) // 60):
        dx = rng.randint(x0, x1 - 6)
        P.add(_rect(dx, y0 + 2, dx + rng.randint(2, 5), y0 + 4), -1)


# ---------------------------------------------------------------- brick (cook room, behind the furnace)
def brick_wall(P, rng, x0, x1, y0, y1, plume_cx, seed=0.0):
    bw, bh = 18, 8
    m_all = _rect(x0, y0, x1, y1)
    P.fill(m_all, 'stone', 1)                                         # mortar
    P.fill(m_all & ((YY - y0) % bh == bh - 1), 'stone', 0)            # its shadowed bed joint
    for r, yy in enumerate(range(y0, y1, bh)):
        off = (r % 2) * (bw // 2) + (3 if r % 5 == 2 else 0)
        for xx in range(x0 - off - bw, x1, bw):
            xa, xb = max(x0, xx), min(x1, xx + bw - 1)
            if xb - xa < 2:
                continue
            ya, yb = yy, min(y1, yy + bh - 1)
            m = _rect(xa, ya, xb, yb)
            h = rng.random()
            ramp, base = (('red', 2) if h < 0.45 else ('red', 3) if h < 0.66 else ('red', 1) if h < 0.8
                          else ('copper', 2) if h < 0.94 else ('copper', 1))
            P.fill(m, ramp, base)
            P.fill(m & (YY == ya), ramp, base + 1)                     # lit top arris
            P.fill(m & (XX == xa) & (YY > ya), ramp, base + 1) if xa == xx else None
            P.fill(m & (YY == yb - 1), ramp, max(0, base - 1))          # shaded bottom
            P.fill(m & (XX == xb - 1) & (YY > ya), ramp, max(0, base - 1))
            tex = hashf(np.floor(XX / 2), np.floor(YY / 2), xx * 0.37 + r) < 0.12
            P.add(m & tex & (YY > ya) & (YY < yb - 1), -1)             # the fired clay's pits, in pairs
            if rng.random() < 0.08:                                    # spalled: the face has come away
                sx = rng.randint(xa + 2, max(xa + 3, xb - 7))
                sp = _rect(sx, ya + 1, min(xb - 1, sx + rng.randint(4, 8)), yb - 1)
                sp &= hashf(XX, YY, 9.0 + xx) < 0.92
                P.fill(sp, ramp, base + 1)
                P.add(sp & ~sh(sp, 1, 0), -2)
                P.add(sp & ~sh(sp, 0, 1), -1)
    # soot: a plume rising from the furnace top, darkest low down, ragged edged
    t = np.clip((YY - y0) / max(1, (y1 - y0)), 0, 1)
    half = (x1 - x0) * (0.16 + 0.3 * t) * (1 + 0.25 * (vnoise(YY / 14.0, 0.5, seed) - 0.5))
    d = np.abs(XX - plume_cx) / np.maximum(half, 1)
    d += 0.35 * (fbm(XX / 18.0, YY / 22.0, seed + 3.0) - 0.5)
    b = bayer(SH, SW)
    P.add(m_all & ((d < 0.62) | ((d < 0.9) & (b < (0.9 - d) * 3.3))), -1)
    P.add(m_all & (d < 0.32) & (t > 0.35), -1)
    # grime from the furnace top and a few hairline cracks in the joints
    for _ in range(3):
        cx = rng.randint(x0 + 10, x1 - 10)
        cy = rng.randint(y0 + 20, y1 - 30)
        for k in range(rng.randint(10, 26)):
            cx += rng.choice((-1, 0, 0, 1))
            P.fill((XX == cx) & (YY == cy + k), 'stone', 0)


# ---------------------------------------------------------------- the bedroom
WAIN4 = 196                 # top of the cedar wainscot
TIE_Y = 60                  # tie rail (nageshi)
POSTS4 = (320,)             # the free-standing post in the middle of the back wall


def plaster_wall(P, rng, x0, x1, seed=0.0):
    """Structure: plaster laid flat (aged later), a cedar-board wainscot with its rail and skirting,
    the middle post and the tie rail."""
    y0, y1 = WALL_TOP, BASE[0]
    P.fill(_rect(x0, y0, x1, WAIN4), 'paper', 2)
    # cedar wainscot: vertical boards, each its own tone, grain, nails at the rails behind
    bx = x0
    n = 0
    while bx < x1:
        bw = rng.choice((11, 12, 13, 14, 15, 16))
        if x1 - (bx + bw) < 7:
            bw = x1 - bx
        m = _rect(bx, WAIN4 + 4, bx + bw, y1)
        base = rng.choice((2, 2, 3, 3, 1, 4)) if rng.random() > 0.06 else 1
        P.fill(m, 'wood', base)
        lv = _grain(YY + n * 83.0, XX - bx, seed + n * 1.9, bw, ring=3.2)
        P.add(m, np.clip(lv, -2, 1))
        P.fill(m & (XX == bx), 'wood', 0)
        P.fill(m & (XX == bx + 1), 'wood', min(5, base + 1))
        P.fill(m & (XX == bx + bw - 1), 'wood', max(1, base - 1))
        for ny in (WAIN4 + 10, y1 - 8):
            nail(P, bx + bw // 2, ny, rust=rng.choice((0, 0, 2, 4)))
        # the foot has rotted, darker and ragged
        rh = rng.randint(2, 9)
        P.add(m & (YY >= y1 - rh), -1)
        if rng.random() < 0.3:
            P.add(m & (YY >= y1 - rh // 2) & (XX > bx + 1), -1)
        bx += bw
        n += 1
    # wainscot rail
    m = _rect(x0, WAIN4, x1, WAIN4 + 4)
    P.fill(m, 'wood', 2)
    P.fill(m & (YY == WAIN4), 'wood', 4)
    P.fill(m & (YY == WAIN4 + 1), 'wood', 3)
    P.fill(m & (YY == WAIN4 + 3), 'wood', 0)
    P.add(_rect(x0, WAIN4 + 4, x1, WAIN4 + 5), -1)                     # its shadow on the boards
    # the middle post: chamfered, lit on the left
    for px_ in POSTS4:
        m = _rect(px_ - 5, y0, px_ + 5, y1)
        P.fill(m, 'wood', 2)
        lv = _grain(YY * 1.0, XX - px_ + 5, seed + 9.0, 10, ring=3.4)
        P.add(m, np.clip(lv, -2, 1))
        P.fill(m & (XX == px_ - 5), 'wood', 1)
        P.fill(m & (XX == px_ - 4), 'wood', 4)                         # lit chamfer
        P.fill(m & (XX == px_ - 3), 'wood', 3)
        P.fill(m & (XX == px_ + 3), 'wood', 1)                         # shaded chamfer
        P.fill(m & (XX == px_ + 4), 'wood', 0)
    # tie rail (nageshi): above the eye, so you see its underside below the face
    m = _rect(x0, TIE_Y, x1, TIE_Y + 9)
    P.fill(m, 'wood', 3)
    lv = _grain(XX * 1.0, YY - TIE_Y, seed + 11.0, 7, ring=3.0)
    P.add(m, np.clip(lv, -2, 1))
    P.fill(m & (YY == TIE_Y), 'wood', 4)
    P.fill(m & (YY == TIE_Y + 6), 'wood', 2)
    P.fill(m & (YY >= TIE_Y + 7), 'wood', 1)                            # underside
    P.fill(m & (YY == TIE_Y + 8), 'wood', 0)


def plaster_age(P, rng, x0, x1, holes=((22, 138, 44, 46), (452, 146, 58, 40), (318, 74, 40, 24)),
                stains=((70, 96, 9), (222, 60, 7), (402, 120, 11), (520, 70, 8)), seed=0.0, plaster=None):
    """Mottling in three tones, soot under the tie rail, grime low down, water stains with tide
    lines, hairline cracks, nail holes, and holes where the plaster has fallen to show the
    straw-and-clay coat and the woven bamboo lath."""
    if plaster is None:
        plaster = P.is_('paper') & _rect(x0, WALL_TOP, x1, FLOOR)
    n = 0.55 * fbm(XX / 40.0, YY / 30.0, seed + 3.0) + 0.3 * vnoise(XX / 12.0, YY / 9.0, seed + 7.0) + \
        0.15 * vnoise(XX / 4.0, YY / 4.0, seed + 9.0)
    v = n + (bayer(SH, SW) - 0.47) * 0.035
    v -= 0.22 * np.clip(1 - (YY - TIE_Y - 9) / 18.0, 0, 1)                    # soot under the tie rail
    v -= 0.1 * np.clip((YY - 150) / 46.0, 0, 1)                               # grime toward the floor
    lvl = np.where(v < 0.3, 1, np.where(v < 0.66, 2, 3))
    P.fill(plaster, 'paper', lvl)
    P.fill(plaster & (v < 0.13), 'paper', 0)
    # water stains running down from the rail, each with a tide line
    for (sx, ln, w0) in stains:
        X = x0 + sx
        off = 0.0
        st = np.zeros((SH, SW), bool)
        for k in range(ln):
            off += rng.uniform(-0.4, 0.4)
            ww = w0 * (1 - 0.6 * (k / ln) ** 2) + 1.5 * math.sin(k * 0.21)
            a, b = int(X + off - ww / 2), int(X + off + ww / 2) + 1
            st[TIE_Y + 9 + k, max(0, a):min(SW, b)] = True
        st &= plaster
        cloud = vnoise(XX / 5.0, YY / 9.0, sx * 0.3) > 0.4
        st &= cloud | shrink(st, 2)
        P.add(st, -1)
        edge = sh(st, 1, 0) & ~st & plaster
        P.add(edge & (YY > TIE_Y + 9 + ln * 0.55), -1)                       # the tide line where it dried
    # hairline cracks (a dark line with a lit lip under it)
    for _ in range(9):
        cx, cy = rng.randint(x0 + 20, x1 - 20), rng.randint(TIE_Y + 14, WAIN4 - 20)
        dx = rng.uniform(-0.7, 0.7)
        L = rng.randint(10, 34)
        fx, fy = float(cx), float(cy)
        for k in range(L):
            ix, iy = int(fx), int(fy)
            if 0 <= ix < SW - 1 and 0 <= iy < SH - 1 and plaster[iy, ix]:
                P.fill((XX == ix) & (YY == iy), 'paper', 0)
                if plaster[iy + 1, ix]:
                    P.add((XX == ix) & (YY == iy + 1), 1)
            fx += dx + rng.uniform(-0.7, 0.7)
            fy += rng.uniform(0.5, 1.0)
            if rng.random() < 0.08:
                dx = -dx
    # nail holes and a rusty nail
    for (hx, hy) in ((150, 96), (300, 84), (470, 110), (520, 150)):
        P.fill((XX == x0 + hx) & (YY == hy) & plaster, 'wood', 0)
        P.fill((XX == x0 + hx + 1) & (YY == hy) & plaster, 'paper', 0)
    nail(P, x0 + 300, 83, rust=12)
    # fallen patches
    for (hx, hy, hw, hh) in holes:
        lath_hole(P, rng, x0 + hx, hy, hw, hh, plaster)


def lath_hole(P, rng, x, y, w, h, plaster):
    """Plaster fallen away: the broken crust (lit on its lower-right lip, shadowed on its upper-left
    inner edge), the rough straw-and-clay coat, and in the middle the woven bamboo lath tied with
    cord, dark gaps between the canes."""
    b = blob(rng, w, h, n=8, rmin=0.2, rmax=0.42)
    m = np.zeros((SH, SW), bool)
    m[y:y + h, x:x + w] = b[:SH - y, :SW - x]
    m &= plaster
    coat = shrink(m, 2)
    core = shrink(m, 5)
    # straw and clay coat
    P.fill(m, 'copper', 1)
    cl = hashf(np.floor(XX / 2.0), np.floor(YY / 2.0), x * 0.7)
    P.fill(m & (cl < 0.4), 'wood', 2)
    P.fill(m & (cl > 0.82), 'paper', 0)
    straw = m & (hashf(XX, YY, 5.0) > 0.95)
    P.fill(straw, 'gold', 1)
    # the lath: split bamboo canes, uprights about every 5 px, cross canes woven over and under every 6
    cv_ = np.floor((XX - x) / 5.0)
    jx = np.round(hashf(cv_, x) * 1.4)                                  # no two canes quite in line
    vx = np.mod(XX - x - jx, 5.0)
    hy = np.mod(YY - y + np.round(hashf(np.floor((YY - y) / 6.0), y) * 1.2), 6.0)
    gap = core & (vx > 1) & (hy > 1)
    P.fill(gap, 'wood', 0)
    P.fill(gap & (hashf(XX, YY, 8.0) > 0.55), 'copper', 0)              # clay squeezed through
    P.fill(gap & (hashf(np.floor(XX / 2), np.floor(YY / 2), 9.0) > 0.85), 'ink', 0)
    broke = hashf(cv_, np.floor((YY - y) / 9.0), 4.0) < 0.12
    vc = core & (vx <= 1) & ~broke
    P.fill(vc & (vx < 1), 'paper', 3)
    P.fill(vc & (vx >= 1), 'paper', 1)
    P.fill(vc & (np.mod(YY - y + cv_ * 4, 13) < 1), 'wood', 2)          # cane nodes
    hc = core & (hy <= 1) & (vx > 1)
    over = ((np.floor((XX - x) / 5.0) + np.floor((YY - y) / 6.0)) % 2) == 0
    P.fill(hc & (hy < 1), 'paper', 2)
    P.fill(hc & (hy < 1) & ~over, 'paper', 1)
    P.fill(hc & (hy >= 1), 'wood', 1)
    P.fill(core & (hashf(XX, YY, 12.0) > 0.98), 'paper', 0)             # cord ties
    # the hole's inner shadow under the broken crust (top / left inner edge)
    P.fill(m & ~sh(m, 1, 0), 'wood', 0)
    P.fill(m & sh(m, 1, 0) & ~sh(m, 2, 0) & ~core, 'wood', 1)
    P.fill(m & ~sh(m, 0, 1) & ~core, 'wood', 1)
    # the crust: thickness lit on the lower-right lip, a shadowed rim above
    out = ~m & plaster
    P.fill(out & (sh(m, -1, 0) | sh(m, 0, -1)), 'paper', 4)
    P.fill(out & (sh(m, 1, 0) | sh(m, 0, 1)) & ~(sh(m, -1, 0) | sh(m, 0, -1)), 'paper', 1)
    # crumbs fallen on the wainscot rail below
    for _ in range(5):
        fx = x + rng.randint(0, w)
        P.fill((XX == fx) & (YY == WAIN4 - 1), 'paper', 3)
        P.fill((XX == fx + 1) & (YY == WAIN4 - 1), 'paper', 1)
