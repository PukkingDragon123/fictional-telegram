"""The deco helper's card sheet (restaurant, decor, woodwork and weather props) -> tex/cards_deco.*

    <bvenv python> tools/blender/textures.py --sheet deco

APPEND ONLY: cards pack in the order yielded and the models bake their UVs from the json.
All painted at 96 px per world unit (signs: 8+ px per font pixel), hard pixels, an ink outline, a
small palette, no gradients.
"""
import math

SIZE = (512, 512)  # fixed: the models bake normalised UVs, so the sheet never changes size


def _neon(T, text, col, S=10, seed=3):
    """neon-tube letters in the 3x5 sign font: a dark mount, the coloured tube, a hot white core"""
    text = text.upper()
    w = 8 + sum((len(T.FONT[ch][0]) + 1) * S for ch in text) - S
    h = 5 * S + 8
    c = T.card(w, h, seed)
    cells = []
    x = 4
    for ch in text:
        g = T.FONT[ch]
        for r in range(5):
            for k in range(len(g[0])):
                if g[r][k] == '#':
                    cells.append((x + k * S, 4 + r * S, r, k, g))
        x += (len(g[0]) + 1) * S
    hot = T.shade(col, 1.5)
    for (x0, y0, r, k, g) in cells:  # each font pixel a full block of tube colour, lit top edge
        c.rect(x0, y0, x0 + S, y0 + S, col)
    for (x0, y0, r, k, g) in cells:  # the white-hot core runs through the middle of every stroke
        m0, m1 = S // 2 - 2, S // 2 + 2
        c.rect(x0 + m0, y0 + m0, x0 + m1, y0 + m1, hot)
        if k + 1 < len(g[0]) and g[r][k + 1] == '#':
            c.rect(x0 + m0, y0 + m0, x0 + S + m1, y0 + m1, hot)
        if r + 1 < 5 and g[r + 1][k] == '#':
            c.rect(x0 + m0, y0 + m0, x0 + m1, y0 + S + m1, hot)
        c.rect(x0 + S // 2 - 1, y0 + S // 2 - 1, x0 + S // 2 + 1, y0 + S // 2 + 1, 0xfffbf0)
    c.outline_alpha(T.shade(col, 0.45) if hasattr(T, 'shade') else 0x301020, 1.0)
    c.quantize(8)
    return c


def _tuft(T, seed, flowers=True):
    c = T.card(32, 18, seed)
    for _ in range(9):  # blades fan up from the root
        x0 = c.r(8, 24)
        a = -math.pi / 2 + c.r(-0.7, 0.7)
        L = c.r(8, 16)
        col = c.pick([0x4f8b3c, 0x5c9a44, 0x6aa84a, 0x3f7a31])
        c.stroke(x0, 17, a, L, 2.2, col, taper=0.8)
    if flowers:
        for _ in range(2):
            x, y = c.r(7, 25), c.r(3, 8)
            col = c.pick([0xf6f1e6, 0xf3c335, 0xf06d9c, 0x9a86ea])
            c.rect(x - 1, y - 1, x + 2, y + 2, col)
            c.rect(x, y, x + 1, y + 1, 0xf3c335 if col != 0xf3c335 else 0xc8701c)
    c.outline_alpha(0x1e3a1a, 0.8)
    c.quantize(8)
    return c


def _grill(T):
    """bbq food on the grate, seen from above: sausages, corn, a fish, peppers, a burger"""
    c = T.card(44, 34, 21)
    for i, y in enumerate((4, 9)):  # sausages
        for x in (4, 15):
            c.rect(x, y, x + 9, y + 4, 0xa8482a)
            c.rect(x + 1, y, x + 8, y + 1, 0xd8704a)
            c.rect(x + 3, y + 1, x + 4, y + 4, 0x5a2414)
            c.rect(x + 6, y + 1, x + 7, y + 4, 0x5a2414)
    c.rect(27, 4, 41, 10, 0xf0c040)  # corn cob
    for x in range(28, 41, 2):
        c.rect(x, 5, x + 1, 9, 0xf6d870)
        c.rect(x, 7, x + 1, 8, 0xc89a20)
    c.rect(26, 5, 28, 9, 0x8ab04a)
    c.poly([(4, 22), (16, 17), (24, 22), (16, 27)], 0xd8905a)  # fish
    c.poly([(24, 22), (29, 18), (29, 26)], 0x9ab0a0)
    c.rect(8, 20, 10, 22, 0x1a1a1a)
    for x in (12, 16, 20):
        c.rect(x, 19, x + 1, 25, 0x8a4a2a)
    c.rect(32, 15, 42, 25, 0x7a3a20)  # burger patty
    c.rect(33, 16, 41, 18, 0xa85a34)
    c.rect(34, 20, 36, 21, 0x5a2414); c.rect(38, 22, 40, 23, 0x5a2414)
    for (x, y, col) in ((5, 28, 0x58a040), (13, 28, 0xd8302a), (21, 28, 0xf0c020), (29, 28, 0x58a040)):  # peppers
        c.rect(x, y, x + 6, y + 4, col)
        c.rect(x + 1, y, x + 5, y + 1, T.shade(col, 1.3) if hasattr(T, 'shade') else col)
        c.rect(x + 6, y + 1, x + 7, y + 3, 0x3a6a2a)
    c.outline_alpha(0x2a1408, 1.0)
    c.quantize(14)
    return c


def _bulbs(T):
    """string-light bulbs (glow card): four fat bulbs hanging from their sockets, no wire"""
    c = T.card(96, 16, 31)
    cols = [0xffd070, 0xffb860, 0xffe8a0, 0xff9a70]
    for i, x in enumerate((12, 36, 60, 84)):
        col = cols[i]
        c.rect(x - 2, 0, x + 2, 4, 0x3a3430)
        c.rect(x - 4, 4, x + 4, 12, col)
        c.rect(x - 3, 12, x + 3, 14, col)
        c.rect(x - 2, 5, x, 9, 0xfffbe6)
    c.outline_alpha(0x4a3020, 1.0)
    c.quantize(8)
    return c


def _pennants(T):
    """a strand of bunting triangles (lit cut-out)"""
    c = T.card(96, 22, 41)
    cols = [0xd23a2e, 0xf2c230, 0x3ab0a0, 0x9a86ea, 0xf6f2ea]
    c.rect(0, 0, 96, 2, 0xd8c090)
    for i in range(5):
        x = 4 + i * 19
        col = cols[i]
        c.poly([(x, 2), (x + 15, 2), (x + 7.5, 20)], col)
        c.poly([(x, 2), (x + 15, 2), (x + 15, 4), (x, 4)], T.shade(col, 0.8) if hasattr(T, 'shade') else col)
        c.rect(x + 6, 6, x + 9, 9, T.shade(col, 1.2) if hasattr(T, 'shade') else col)
    c.outline_alpha(0x3a2418, 1.0)
    c.quantize(10)
    return c


def _planter(T):
    """planter box planting (front view, 64 x 34): tulips, daisies, lavender spikes, herbs"""
    c = T.card(64, 34, 51)
    for _ in range(30):
        x, y = c.r(3, 61), c.r(20, 31)
        c.dab(x, y, c.r(2.2, 3.4), c.pick([0x2f6a2a, 0x3f7a31]), squash=0.7)
    for _ in range(30):
        x, y = c.r(3, 61), c.r(18, 30)
        c.dab(x, y, c.r(1.6, 2.6), c.pick([0x4f8b3c, 0x5c9a44, 0x6aa84a]), squash=0.7, angle=c.r(0, 3.14))
    for i in range(10):
        x = 4 + i * 6 + c.r(-1, 1)
        kind = i % 4
        if kind == 0:  # tulip
            c.rect(x, 12, x + 1, 22, 0x3f7a31)
            col = c.pick([0xe8344a, 0xf2c230, 0xf06a8a])
            c.rect(x - 2, 6, x + 3, 12, col)
            c.rect(x - 2, 5, x - 1, 7, col); c.rect(x + 2, 5, x + 3, 7, col)
            c.rect(x - 1, 7, x, 10, 0xffffff if col != 0xf2c230 else 0xfff0a0)
        elif kind == 1:  # daisy
            c.rect(x, 14, x + 1, 22, 0x3f7a31)
            c.rect(x - 2, 11, x + 3, 15, 0xf6f1e6)
            c.rect(x - 1, 10, x + 2, 16, 0xf6f1e6)
            c.rect(x, 12, x + 1, 14, 0xf3c335)
        elif kind == 2:  # lavender
            c.rect(x, 9, x + 1, 22, 0x4f8b3c)
            for y in range(2, 12, 2):
                c.rect(x - 1, y, x + 2, y + 2, 0x9a86ea if y % 4 else 0x7a5ac8)
        else:  # herbs
            for k in range(3):
                c.dab(x + c.r(-1.5, 1.5), 14 + k * 2.5, 2.0, c.pick([0x6aa84a, 0x8ac060]))
    c.outline_alpha(0x1e3a1a, 0.9)
    c.quantize(14)
    return c


def _note(T, col, seed):
    c = T.card(14, 20, seed)
    c.rect(1, 13, 7, 19, col)
    c.rect(5, 2, 7, 16, col)
    c.rect(7, 2, 11, 4, col)
    c.rect(9, 4, 12, 7, col)
    c.rect(2, 14, 4, 16, 0xffffff)
    c.outline_alpha(0x301020, 1.0)
    c.quantize(5)
    return c


def _flame(T):
    """a torch flame (glow card, 24 x 32): a fat orange tongue, a yellow heart, a white tip"""
    c = T.card(24, 32, 61)
    c.poly([(3, 31), (21, 31), (19, 18), (15, 12), (13, 2), (9, 14), (5, 17)], 0xff7a20)
    c.poly([(6, 31), (18, 31), (16, 20), (12, 9), (9, 20)], 0xffb030)
    c.poly([(9, 31), (15, 31), (14, 23), (12, 16), (10, 23)], 0xffe070)
    c.rect(11, 25, 13, 31, 0xfff4b0)
    c.rect(4, 8, 6, 10, 0xffb030); c.rect(18, 5, 20, 7, 0xff7a20)
    c.quantize(6)
    return c


def _glyphs(T, c, text, x, y, S, col, lit=None, shadow=None):
    """stamp 3x5 font text on canvas c at (x, y), S px per font pixel; returns the end x"""
    for ch in text.upper():
        g = T.FONT[ch]
        for r in range(5):
            for k in range(len(g[0])):
                if g[r][k] == '#':
                    if shadow is not None:
                        c.rect(x + k * S + 1, y + r * S + 1, x + k * S + S + 1, y + r * S + S + 1, shadow)
        for r in range(5):
            for k in range(len(g[0])):
                if g[r][k] == '#':
                    c.rect(x + k * S, y + r * S, x + k * S + S, y + r * S + S, col)
                    if lit is not None and (r == 0 or g[r - 1][k] != '#'):
                        c.rect(x + k * S, y + r * S, x + k * S + S, y + r * S + max(1, S // 4), lit)
        x += (len(g[0]) + 1) * S
    return x


def _tw(T, text, S):
    return sum((len(T.FONT[ch][0]) + 1) * S for ch in text.upper()) - S


def _tips(T):
    """the tip jar's paper label: cream paper, red bands, TIPS in dark red (S 6)"""
    S = 6
    w, h = _tw(T, 'TIPS', S) + 16, 5 * S + 16
    c = T.card(w, h, 81)
    c.fill(0xf4ead0)
    for _ in range(40):
        c.dab(c.r(0, w), c.r(0, h), c.r(0.5, 1.2), c.pick([0xeadcc0, 0xfaf2dc]))
    c.rect(0, 0, w, 4, 0xd23a2e); c.rect(0, h - 4, w, h, 0xd23a2e)
    _glyphs(T, c, 'TIPS', 8, 8, S, 0x8a2216, lit=0xb03a2a)
    c.outline_alpha(0x5a1a10, 1.0)
    c.quantize(10)
    return c


def _price_chalk(T):
    """the price board's chalk face (58 x 100): two fat yellow $, a dotted rule, a chart that only goes up"""
    c = T.card(58, 100, 83)
    c.fill(0x2a3430)
    for _ in range(90):
        c.dab(c.r(0, 58), c.r(0, 100), c.r(0.6, 1.6), c.pick([0x34403a, 0x26302c, 0x303c36]))
    D = ['..#..', '.####', '###..', '###..', '.###.', '..###', '..###', '####.', '..#..']
    for ox in (5, 31):
        for r, row in enumerate(D):
            for k, ch in enumerate(row):
                if ch == '#':
                    c.rect(ox + k * 4, 6 + r * 4, ox + k * 4 + 4, 6 + r * 4 + 4, 0xf8dc70)
                    c.rect(ox + k * 4, 6 + r * 4, ox + k * 4 + 4, 6 + r * 4 + 1, 0xfff0b0)
    for x in range(5, 54, 6):
        c.rect(x, 50, x + 3, 52, 0xe8e4d8)
    c.rect(6, 58, 8, 92, 0xe8e4d8); c.rect(6, 90, 54, 92, 0xe8e4d8)
    pts = [(10, 86), (16, 80), (22, 82), (28, 74), (34, 76), (40, 66), (46, 62)]
    for (a, b) in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], 0xff8a8a, width=2.4)
    c.poly([(42, 60), (52, 56), (48, 66)], 0xff8a8a)
    c.quantize(10)
    return c


def _poster(T):
    """the PR billboard poster (184 x 116): sun-ray sky, a grass strip, a smiling bear in a suit giving a
    thumbs up, YUM! in red, five gold stars, a steaming plate of fish"""
    W, H = 184, 116
    c = T.card(W, H, 85)
    cx, cy = 58, 52
    for y in range(H):
        for x in range(0, W, 2):
            a = math.atan2(y - cy, x - cx)
            col = 0x8fd4f4 if int((a + math.pi) / (2 * math.pi / 18)) % 2 else 0xb8e6fa
            c.rect(x, y, x + 2, y + 1, col)
    c.rect(0, H - 12, W, H, 0x6ab04a)
    for x in range(0, W, 5):
        c.rect(x, H - 14, x + 2, H - 11, 0x7ac05a)
    # the suit: a trapezoid torso, white V, red tie
    c.poly([(26, H), (90, H), (82, 74), (34, 74)], 0x2a3a6a)
    c.poly([(48, 74), (68, 74), (58, 98)], 0xf6f2ea)
    c.poly([(55, 76), (61, 76), (62, 94), (58, 100), (54, 94)], 0xd23a2e)
    c.rect(36, 82, 40, 84, 0x34508a); c.rect(78, 90, 82, 92, 0x34508a)
    # head, ears, muzzle, face
    for ex in (30, 86):
        c.dab(ex, 20, 11, 0x8a5a3a); c.dab(ex, 20, 6, 0xf0a0a0)
    c.dab(cx, 44, 30, 0x6a4428)
    c.dab(cx, 43, 28, 0x8a5a3a)
    c.dab(cx - 9, 34, 10, 0xa06a44)
    c.dab(cx, 58, 13, 0xf0d8b0, squash=0.7)
    for ex in (cx - 15, cx + 15):  # happy closed eyes
        c.rect(ex - 5, 38, ex - 2, 41, 0x2a1a14); c.rect(ex - 2, 35, ex + 2, 38, 0x2a1a14); c.rect(ex + 2, 38, ex + 5, 41, 0x2a1a14)
    c.rect(cx - 24, 50, cx - 18, 54, 0xf09090); c.rect(cx + 18, 50, cx + 24, 54, 0xf09090)
    c.rect(cx - 5, 50, cx + 5, 55, 0x1a1010)
    c.rect(cx - 10, 60, cx + 10, 64, 0x5a1a14); c.rect(cx - 7, 64, cx + 7, 67, 0xd85a6a)
    c.rect(cx - 13, 58, cx - 9, 61, 0x5a1a14); c.rect(cx + 9, 58, cx + 13, 61, 0x5a1a14)
    # thumbs-up paw
    c.rect(90, 100, 110, 108, 0x2a3a6a); c.rect(92, 96, 108, 100, 0xf6f2ea)
    c.dab(100, 89, 8, 0x6a4428); c.dab(100, 88, 7, 0x8a5a3a)
    c.rect(96, 72, 102, 84, 0x6a4428); c.rect(97, 72, 101, 83, 0xa06a44)
    for y in (86, 90, 94):
        c.rect(104, y, 108, y + 1, 0x5a3420)
    # YUM! and the stars
    S = 5
    _glyphs(T, c, 'YUM!', 106, 10, S, 0xe03a3a, lit=0xff6a5a, shadow=0x7a1a14)
    for i in range(5):
        x, y = 112 + i * 14, 50
        c.poly([(x + 6, y), (x + 8, y + 4), (x + 12, y + 5), (x + 9, y + 8), (x + 10, y + 12), (x + 6, y + 10), (x + 2, y + 12), (x + 3, y + 8),
                (x, y + 5), (x + 4, y + 4)], 0xffc83a)
    # a plate of fish, steam
    c.rect(116, 92, 172, 96, 0xf6f2ea); c.rect(118, 96, 170, 98, 0xd8d8d0)
    c.poly([(124, 90), (140, 80), (156, 86), (162, 80), (162, 94), (156, 90), (140, 94)], 0xf8b070)
    c.rect(132, 84, 135, 87, 0x1a1a1a)
    c.rect(146, 78, 148, 84, 0x6ab04a)
    for x in (132, 144, 156):
        c.rect(x, 66, x + 2, 72, 0xffffff); c.rect(x + 2, 60, x + 4, 66, 0xe8f0f8)
    c.outline_alpha(0x2a1a10, 1.0)
    c.quantize(24)
    return c


def _plaque(T, text, S=6):
    """a brass plaque with engraved dark letters"""
    w, h = _tw(T, text, S) + 14, 5 * S + 12
    c = T.card(w, h, 87)
    c.fill(0xd8a840)
    c.rect(0, 0, w, 2, 0xf0d070); c.rect(0, h - 2, w, h, 0x8a6420); c.rect(0, 0, 2, h, 0xf0d070); c.rect(w - 2, 0, w, h, 0x8a6420)
    for _ in range(30):
        c.dab(c.r(2, w - 2), c.r(2, h - 2), c.r(0.5, 1.2), c.pick([0xe0b450, 0xc89838]))
    _glyphs(T, c, text, 7, 6, S, 0x4a2a08, shadow=0xf0d070)
    for (x, y) in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)):
        c.rect(x - 1, y - 1, x + 1, y + 1, 0x8a6420)
    c.outline_alpha(0x4a2a08, 1.0)
    c.quantize(10)
    return c


def _mag(T, bg, art, ac, seed):
    """a magazine cover (18 x 24): white masthead, a big icon"""
    c = T.card(18, 24, seed)
    c.fill(bg)
    c.rect(0, 0, 18, 5, 0xf6f2ea)
    c.rect(2, 1, 16, 2, 0x9a9a9a); c.rect(2, 3, 11, 4, 0xbababa)
    for r, row in enumerate(art):
        for k, ch in enumerate(row):
            if ch == '#':
                c.rect(3 + k * 3, 8 + r * 3, 6 + k * 3, 11 + r * 3, ac)
    c.outline_alpha(0x2a1a10, 1.0)
    c.quantize(6)
    return c


def _calm_bear(T):
    """the stress pail's calm-bear sticker (26 x 24)"""
    c = T.card(26, 24, 89)
    c.dab(5, 5, 4.5, 0xb07848); c.dab(21, 5, 4.5, 0xb07848)
    c.dab(13, 13, 10, 0xb07848)
    c.dab(13, 17, 5, 0xf0d8b0, squash=0.75)
    c.rect(7, 10, 10, 11, 0x3a2010); c.rect(16, 10, 19, 11, 0x3a2010)
    c.rect(11, 14, 15, 16, 0x3a2010)
    c.rect(10, 18, 16, 19, 0x7a3a20)
    c.outline_alpha(0xf6f2ea, 1.0)
    c.outline_alpha(0x2a1a10, 1.0)
    c.quantize(8)
    return c


def _sparkle(T):
    """a glint (glow card, 15 x 15): a white heart, four pale gold arms"""
    c = T.card(15, 15, 95)
    c.rect(6, 1, 9, 14, 0xfff0b0); c.rect(1, 6, 14, 9, 0xfff0b0)
    c.rect(7, 0, 8, 15, 0xfff8d0); c.rect(0, 7, 15, 8, 0xfff8d0)
    c.rect(5, 5, 10, 10, 0xffffff)
    c.quantize(4)
    return c


def _dollar(T):
    """an engraved $ for the gold money bag (14 x 30)"""
    c = T.card(14, 30, 97)
    for r, row in enumerate(['.#.', '###', '#..', '###', '..#', '###', '.#.']):
        for k, ch in enumerate(row):
            if ch == '#':
                c.rect(1 + k * 4, 1 + r * 4, 5 + k * 4, 5 + r * 4, 0x6a4a10)
                c.rect(1 + k * 4, 1 + r * 4, 5 + k * 4, 2 + r * 4, 0x4a2a08)
    c.quantize(3)
    return c


def _roses(T):
    """a climbing rose vine (cut-out, 24 x 64): a wiggly stem, leaf pairs, fat red / pink roses"""
    c = T.card(24, 64, 101)
    x = 12.0
    for y in range(63, 0, -1):  # the stem wanders up
        x += c.r(-0.35, 0.35)
        x = min(16, max(8, x))
        c.rect(int(x), y, int(x) + 2, y + 1, 0x3f6a2a)
    for _ in range(46):  # leaves, dark under light
        lx, ly = c.r(4, 20), c.r(2, 62)
        c.dab(lx, ly + 0.8, c.r(2.4, 3.2), 0x2f6a2a, squash=0.65, angle=c.r(0, 3.14))
    for _ in range(46):
        lx, ly = c.r(4, 20), c.r(2, 62)
        c.dab(lx, ly, c.r(1.8, 2.6), c.pick([0x4f8b3c, 0x5c9a44, 0x6aa84a, 0x7ab84e]), squash=0.65, angle=c.r(0, 3.14))
    for i in range(7):  # roses: a dark cup, a bright swirl, a highlight
        rx, ry = c.r(5, 19), 5 + i * 8.5 + c.r(-1.5, 1.5)
        col = c.pick([0xe8344a, 0xf06a8a, 0xd02a3a, 0xf8a0b8])
        dark = {0xe8344a: 0x9a1a2a, 0xf06a8a: 0xb83a5a, 0xd02a3a: 0x8a1420, 0xf8a0b8: 0xc86a88}[col]
        c.dab(rx, ry + 0.6, 2.9, dark)
        c.dab(rx, ry, 2.5, col)
        c.rect(int(rx) - 1, int(ry) - 1, int(rx) + 1, int(ry), dark)
        c.rect(int(rx), int(ry), int(rx) + 1, int(ry) + 1, dark)
        c.rect(int(rx) - 2, int(ry) - 2, int(rx) - 1, int(ry) - 1, 0xffd0dc)
    c.outline_alpha(0x23401e, 0.8)
    c.quantize(12)
    return c


def _net(T):
    """hockey-net mesh (cut-out, 40 x 28): a white diamond lattice, see-through holes"""
    c = T.card(40, 28, 103)
    for y in range(28):  # two sets of diagonals, one hard pixel wide, 7 px apart
        for x in range(40):
            if (x + y) % 7 == 0:
                c.rect(x, y, x + 1, y + 1, 0xf2f2ee)
            elif (x - y) % 7 == 0:
                c.rect(x, y, x + 1, y + 1, 0xd8d8d4)
    c.rect(0, 0, 40, 2, 0xffffff)  # the top cord
    c.quantize(3)
    return c


def _fish_label(T):
    """the crate's shipping label: cream paper, a red border, FISH stamped in red (S 4)"""
    S = 4
    w, h = _tw(T, 'FISH', S) + 12, 5 * S + 12
    c = T.card(w, h, 105)
    c.fill(0xf4ead0)
    for _ in range(30):
        c.dab(c.r(0, w), c.r(0, h), c.r(0.5, 1.1), c.pick([0xeadcc0, 0xfaf2dc]))
    c.rect(1, 1, w - 1, 3, 0xc83a2a); c.rect(1, h - 3, w - 1, h - 1, 0xc83a2a)
    c.rect(1, 1, 3, h - 1, 0xc83a2a); c.rect(w - 3, 1, w - 1, h - 1, 0xc83a2a)
    _glyphs(T, c, 'FISH', 6, 6, S, 0xb02a20)
    for _ in range(14):  # the stamp ink is patchy
        x, y = c.ri(6, w - 6), c.ri(6, h - 6)
        c.rect(x, y, x + 1, y + 1, 0xf4ead0)
    c.outline_alpha(0x6a4a2a, 1.0)
    c.quantize(8)
    return c


def _fragile(T):
    """a FRAGILE glass label (34 x 30): a red wine glass and a this-way-up arrow on paper"""
    c = T.card(34, 30, 107)
    c.fill(0xf4ead0)
    c.rect(0, 0, 34, 2, 0xc83a2a); c.rect(0, 28, 34, 30, 0xc83a2a)
    R = 0xc83a2a
    c.rect(5, 5, 15, 7, R); c.rect(6, 7, 14, 12, R); c.rect(8, 12, 12, 13, R)  # bowl
    c.rect(9, 13, 11, 21, R); c.rect(6, 21, 14, 23, R)  # stem + foot
    c.rect(7, 7, 9, 10, 0xf08a7a)
    c.rect(24, 8, 27, 24, R)  # arrow shaft
    for k in range(5):
        c.rect(25 - k - 1, 8 + k, 26 + k + 1, 9 + k, R)
    c.outline_alpha(0x6a4a2a, 1.0)
    c.quantize(6)
    return c


def _dial(T):
    """grandfather-clock hood face (58 x 58): a night-blue arch with a gold moon and stars over a cream
    dial in a brass ring, twelve ticks and the hands stuck at five o'clock (dinner time)"""
    import math as _m
    W = H = 58
    c = T.card(W, H, 109)
    cx, cy, R, RA = 29, 30, 21, 28
    for y in range(H):
        for x in range(W):
            dx, dy = x - cx + 0.5, y - cy + 0.5
            d = (dx * dx + dy * dy) ** 0.5
            if d <= R:
                col = 0xf6eedc if d <= R - 4 else (0xe0b048 if (x + y) % 3 else 0xf0d070)
            elif dy < 0 and d <= RA:
                col = 0x2a3a7a
            elif dy < 0 and d <= RA + 1.5:
                col = 0xc89838
            else:
                continue
            c.rect(x, y, x + 1, y + 1, col)
    for (x, y) in ((7, 22), (49, 20), (13, 9), (44, 9), (23, 4)):
        c.rect(x, y, x + 2, y + 2, 0xffffff)
    for y in range(3, 10):  # a crescent moon up in the arch
        for x in range(30, 38):
            a = ((x - 33.5) ** 2 + (y - 6.5) ** 2) ** 0.5
            b = ((x - 35.5) ** 2 + (y - 5.5) ** 2) ** 0.5
            if a <= 3.6 and b > 3.0:
                c.rect(x, y, x + 1, y + 1, 0xf2d27a)
    for k in range(12):  # ticks (fat at 12, 3, 6, 9)
        a = k * _m.pi / 6
        x, y = cx + _m.sin(a) * (R - 7), cy - _m.cos(a) * (R - 7)
        s = 2 if k % 3 == 0 else 1
        c.rect(int(x) - s // 2, int(y) - s // 2, int(x) - s // 2 + s, int(y) - s // 2 + s, 0x2a1a10)
    for t in range(1, 13):  # minute hand to 12
        c.rect(cx - 1, cy - t, cx + 1, cy - t + 1, 0x1a1210)
    for t in range(1, 9):  # hour hand to 5
        a = 5 * _m.pi / 6
        x, y = cx + _m.sin(a) * t, cy - _m.cos(a) * t
        c.rect(int(x) - 1, int(y), int(x) + 1, int(y) + 2, 0x1a1210)
    c.rect(cx - 2, cy - 2, cx + 2, cy + 2, 0xa87828)
    c.outline_alpha(0x3a2410, 1.0)
    c.quantize(10)
    return c


def _cart_tag(T):
    """the flower cart's chalk price tag (30 x 20): chalk flowers and a $2"""
    c = T.card(30, 20, 111)
    c.fill(0x2a3430)
    c.rect(0, 0, 30, 2, 0x8a5a32); c.rect(0, 18, 30, 20, 0x8a5a32); c.rect(0, 0, 2, 20, 0x8a5a32); c.rect(28, 0, 30, 20, 0x8a5a32)
    for (x, y, col) in ((6, 6, 0xf8dc70), (11, 10, 0xf6f2ea), (6, 13, 0xf06a8a)):
        c.rect(x - 1, y, x + 2, y + 1, col); c.rect(x, y - 1, x + 1, y + 2, col)
        c.rect(x, y + 2, x + 1, y + 4, 0x9ad08a)
    _glyphs(T, c, '$2', 13, 5, 2, 0xf6f2ea)
    c.quantize(8)
    return c


def _dry_sign(T):
    """the rain shelter's little board: cream paint, a wood frame, DRY in dark ink (S 4)"""
    S = 4
    w, h = _tw(T, 'DRY', S) + 12, 5 * S + 12
    c = T.card(w, h, 116)
    c.fill(0xf0e6cc)
    for _ in range(24):
        c.dab(c.r(0, w), c.r(0, h), c.r(0.5, 1.1), c.pick([0xe4d8b8, 0xf8f0dc]))
    c.rect(0, 0, w, 2, 0x8a5a32); c.rect(0, h - 2, w, h, 0x6a4424); c.rect(0, 0, 2, h, 0x8a5a32); c.rect(w - 2, 0, w, h, 0x6a4424)
    _glyphs(T, c, 'DRY', 6, 6, S, 0x2a1a14)
    for (x, y) in ((4, 4), (w - 5, 4)):
        c.rect(x, y, x + 1, y + 1, 0x6a6a72)
    c.quantize(8)
    return c


def cards(T):
    yield 'deco_tuft_a', _tuft(T, 7)
    yield 'deco_tuft_b', _tuft(T, 8, flowers=False)
    yield 'deco_grill', _grill(T)
    yield 'deco_neon_bears', _neon(T, "BEAR'S", 0xff5ab0, 10, 3)
    yield 'deco_neon_diner', _neon(T, 'DINER', 0x5af0ff, 10, 4)
    yield 'deco_bulbs', _bulbs(T)
    yield 'deco_pennants', _pennants(T)
    yield 'deco_planter', _planter(T)
    yield 'deco_note_pink', _note(T, 0xff5ab0, 71)
    yield 'deco_note_cyan', _note(T, 0x5af0ff, 72)
    yield 'deco_flame', _flame(T)
    yield 'deco_tips', _tips(T)
    yield 'deco_price_chalk', _price_chalk(T)
    yield 'deco_poster', _poster(T)
    yield 'deco_plaque_reynard', _plaque(T, 'REYNARD')
    yield 'deco_mag_bear', _mag(T, 0xf8d04a, ['#..#', '####', '.##.'], 0x8a5a3a, 91)
    yield 'deco_mag_heart', _mag(T, 0xf06a8a, ['#.#.', '###.', '.#..'], 0xf6f2ea, 92)
    yield 'deco_mag_star', _mag(T, 0x5ab0e8, ['.#..', '###.', '.#..'], 0xffd84a, 93)
    yield 'deco_calm_bear', _calm_bear(T)
    yield 'deco_sparkle', _sparkle(T)
    yield 'deco_dollar', _dollar(T)
    yield 'deco_roses', _roses(T)
    yield 'deco_net', _net(T)
    yield 'deco_fish_label', _fish_label(T)
    yield 'deco_fragile', _fragile(T)
    yield 'deco_dial', _dial(T)
    yield 'deco_cart_tag', _cart_tag(T)
    yield 'deco_dry', _dry_sign(T)
