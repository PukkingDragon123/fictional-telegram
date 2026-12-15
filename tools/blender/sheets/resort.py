"""The resort helper's card sheet (tools/blender/STYLE.md section 4): tex/cards_resort.png + .json.

    <bvenv python> tools/blender/textures.py --sheet resort

Signs (T.sign, 8 px per font pixel, placed at 192 texels / unit) and small hand-painted cut-outs
(96 texels / unit) for the resort facilities, the beaver works, the contraptions, the farm bits and
the defences converted by tools/blender/models/<type>.py (resort helper). Card names are global:
every card here starts with 'resort_'. Cards pack in the order yielded: only ever APPEND.
"""
SIZE = (512, 1024)

INK = 0x2a1a14
CREAM = (0xf6e6b8, 0xf0dcaa, 0xf8ecc4)
WOOD_D = 0x6a4424


def px(c, rows, x, y, cmap):
    """a pixel pattern: rows of chars, '.' = skip, other chars looked up in cmap"""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in cmap:
                c.rect(x + i, y + j, x + i + 1, y + j + 1, cmap[ch])


def txt(T, c, s, x, y, S, col):
    """3x5 sign-font text at S px per font pixel"""
    for ch in s.upper():
        g = T.FONT[ch]
        for r in range(5):
            for k in range(len(g[0])):
                if g[r][k] == '#':
                    c.rect(x + k * S, y + r * S, x + (k + 1) * S, y + (r + 1) * S, col)
        x += (len(g[0]) + 1) * S


def ink(base, lit, foot):
    return (base, lit, foot)


def stripe_tex(T, name, col, seed):
    """a tiling striped canvas texture (64 x 64, 8 px strips -> 0.125 unit at 64 texels / unit): tex/<name>.png"""
    import math
    import os
    c = T.Canvas(64, 64, seed=seed)
    for k in range(8):
        base = col if k % 2 == 0 else 0xf6f0e4
        cc = c.jitter(base, 0.03)
        c.rect(k * 8, 0, k * 8 + 8, 64, cc)
        for _ in range(26):
            c.stroke(k * 8 + c.r(0.8, 7.2), c.r(0, 64), math.pi / 2 + c.r(-0.03, 0.03), c.r(6, 22), 1,
                     cc * c.pick([0.92, 0.96, 1.04, 1.07]), alpha=c.r(0.3, 0.6))
        c.rect(k * 8, 0, k * 8 + 1, 64, T.shade(base, 0.8), alpha=0.7)
        c.rect(k * 8 + 7, 0, k * 8 + 8, 64, T.shade(base, 0.9), alpha=0.5)
    for _ in range(5):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(0.6, 1.2), T.shade(col, 0.7), alpha=0.5)
    c.quantize(10)
    c.save(os.path.join(T.OUT, name + '.png'))


def cards(T):
    sh = T.shade
    # tiling textures of this helper (not cards): striped awning canvas
    stripe_tex(T, 'resort_stripes_red', 0xd23a2e, 91)
    stripe_tex(T, 'resort_stripes_blue', 0x3a7ad0, 92)
    stripe_tex(T, 'resort_stripes_green', 0x2a9a6a, 93)  # [v34 resort] seed colour variants
    # ------------------------------------------------------------------ signs (8 px / font pixel)
    RED_INK = ink(0xc8342a, 0xe8604a, 0x8a2018)
    NAVY_INK = ink(0x2a4a8a, 0x4a6ab0, 0x1e3668)
    yield 'resort_tix', T.sign('TIX', board=CREAM, edge=WOOD_D, ink=RED_INK, outline=0x5a1a10, seed=31)
    yield 'resort_loo', T.sign('LOO', board=CREAM, edge=0x8a8070, ink=NAVY_INK, outline=0x14203a, seed=32, nails=False)
    yield 'resort_ice', T.sign('ICE', board=None, ink=ink(0x9a3a62, 0xc05a84, 0x6a2442), outline=0xfff4f8, seed=33)
    yield 'resort_gifts', T.sign('GIFTS', board=CREAM, edge=WOOD_D, ink=RED_INK, outline=0x5a1a10, seed=34)
    yield 'resort_photo', T.sign('PHOTO', board=(0x2a1a2a, 0x332033, 0x241624), edge=0xd8a840,
                                 ink=ink(0xffe27a, 0xfff4c0, 0xd8a840), outline=0x140a14, seed=35)
    yield 'resort_photo_glow', T.sign('PHOTO', glow=True, seed=35)
    yield 'resort_towel', T.sign('TOWEL', board=CREAM, edge=WOOD_D, ink=NAVY_INK, outline=0x14203a, seed=36)
    yield 'resort_spa', T.sign('SPA', board=(0xf6f2ea, 0xeee8dc, 0xfaf6ee), edge=0xd8a840,
                               ink=ink(0x2a8a86, 0x4ab8b0, 0x1a5a58), outline=0x0e3a38, seed=37, nails=False)
    yield 'resort_closed', T.sign('CLOSED', board=(0xd23a2e, 0xc8342a, 0xdc463a), edge=0x8a2018,
                                  ink=ink(0xf6f2ea, 0xffffff, 0xd8d0c4), outline=0x5a1010, seed=38, nails=False)
    for n in ('1', '2'):
        yield 'resort_n' + n, T.sign(n, board=(0xf6f2ea, 0xeee8dc, 0xfaf6ee), edge=0x8a8070, ink=NAVY_INK,
                                     outline=0x14203a, seed=40 + int(n), nails=False, pad=10)

    # ------------------------------------------------------------------ info-board map (96 tpu)
    c = T.card(76, 58, 51)
    c.fill(0xf2e2b4)
    for _ in range(90):
        c.stroke(c.r(0, 76), c.r(0, 58), c.r(-0.1, 0.1), c.r(4, 16), 1, c.pick([0xeedcaa, 0xf6e8c0, 0xe8d4a0]), alpha=0.6)
    for (x, y) in ((0, 0), (75, 0), (0, 57), (75, 57)):
        c.dab(x, y, 3, 0xd8c08a)
    c.dab(34, 30, 17, 0x2a98c8, squash=0.72)  # the pond
    c.dab(34, 30, 15, 0x3aa8d8, squash=0.7)
    c.dab(30, 26, 7, 0x6ac8e8, squash=0.5)
    c.rect(33, 29, 38, 33, 0x5aa84a)  # island
    c.rect(34, 28, 37, 29, 0x7ac85a)
    for (x, y) in ((6, 52), (11, 50), (16, 49), (21, 51), (55, 47), (60, 44), (63, 39), (64, 33), (63, 27), (60, 21), (55, 17), (49, 13)):
        c.rect(x, y, x + 2, y + 2, 0x9a6a3a)
    c.rect(56, 6, 64, 13, 0xc8743a); c.rect(55, 5, 65, 7, 0x8a3a22)  # the lodge
    c.rect(8, 8, 16, 15, 0x5ab8b0); c.rect(7, 7, 17, 9, 0x2a7a78)  # the spa
    px(c, ['#...#', '.#.#.', '..#..', '.#.#.', '#...#'], 8, 41, {'#': 0xd23a2e})  # YOU ARE HERE
    txt(T, c, 'YOU', 15, 43, 1, 0xa82a22)
    px(c, ['.#.', '###', '.#.'], 67, 49, {'#': INK})  # compass
    c.rect(68, 46, 69, 48, INK)
    c.quantize(14)
    yield 'resort_map', c

    # ------------------------------------------------------------------ pennant bunting (souvenirs)
    c = T.card(100, 26, 52)
    cols = [0xd84a3a, 0xf2c230, 0x3a8ae8, 0x4aa85a]
    import math
    for x in range(100):
        y = 3 + round(math.sin(x / 99 * math.pi) * 4)
        c.rect(x, y, x + 1, y + 2, 0xd8c090)
        if x % 12 == 4 and x < 94:
            col = cols[(x // 12) % 4]
            c.poly([(x, y + 1), (x + 9, y + 1), (x + 4.5, y + 15)], col)
            c.rect(x, y + 1, x + 9, y + 3, sh(col, 1.25))
            c.poly([(x + 5, y + 3), (x + 9, y + 1), (x + 4.5, y + 15)], sh(col, 0.82))
    c.outline_alpha(INK, 1.0)
    c.quantize(12)
    yield 'resort_pennants', c

    # ------------------------------------------------------------------ "I <3 FISH" shirt
    c = T.card(42, 36, 53)
    c.poly([(10, 1), (17, 1), (21, 5), (25, 1), (32, 1), (41, 9), (35, 15), (33, 13), (33, 35), (9, 35), (9, 13), (7, 15), (1, 9)], 0xf6f2ea)
    c.poly([(25, 3), (32, 3), (39, 9), (35, 13), (31, 9), (31, 33), (25, 33)], 0xe4ded2)
    c.rect(17, 1, 26, 3, 0xd8d0c4)
    px(c, ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'], 12, 12, {'#': 0xd84a5a})
    px(c, ['.##.', '##.#'], 13, 13, {'#': 0xf08a8a})
    px(c, ['.###..#', '#o#####', '.###..#'], 22, 22, {'#': 0x3a8ae8, 'o': INK})
    c.outline_alpha(0x3a3440, 1.0)
    c.quantize(10)
    yield 'resort_shirt', c

    # ------------------------------------------------------------------ foam fish hats on a shelf
    c = T.card(96, 20, 54)
    for k in range(4):
        x0 = 3 + k * 23
        col = 0xf2c230 if k % 2 else 0xf08a3a
        c.poly([(x0, 10), (x0 + 5, 4), (x0 + 13, 4), (x0 + 17, 8), (x0 + 21, 3), (x0 + 21, 17), (x0 + 17, 12), (x0 + 13, 16), (x0 + 5, 16)], col)
        c.poly([(x0 + 2, 9), (x0 + 6, 5), (x0 + 13, 5), (x0 + 13, 8), (x0 + 3, 9)], sh(col, 1.2))
        c.rect(x0 + 4, 8, x0 + 6, 10, INK)
        c.rect(x0 + 4, 8, x0 + 5, 9, 0xffffff)
        c.rect(x0 + 9, 12, x0 + 14, 14, sh(col, 0.8))
    c.outline_alpha(INK, 1.0)
    c.quantize(10)
    yield 'resort_hats', c

    # ------------------------------------------------------------------ a row of souvenir mugs
    c = T.card(96, 18, 55)
    for k in range(5):
        x0 = 4 + k * 19
        col = 0xf6f2ea if k % 2 else 0x5ab0e8
        c.rect(x0, 3, x0 + 11, 17, col)
        c.rect(x0, 3, x0 + 11, 5, sh(col, 1.1))
        c.rect(x0 + 8, 5, x0 + 11, 17, sh(col, 0.82))
        c.rect(x0 + 11, 6, x0 + 15, 8, col); c.rect(x0 + 13, 8, x0 + 15, 13, col); c.rect(x0 + 11, 13, x0 + 15, 15, col)
        c.rect(x0 + 3, 8, x0 + 6, 11, 0xd84a5a if k % 2 else 0xf6f2ea)
    c.outline_alpha(0x2a2a3a, 1.0)
    c.quantize(10)
    yield 'resort_mugs', c

    # ------------------------------------------------------------------ photo strip (3 frames)
    c = T.card(22, 52, 56)
    c.fill(0xf6f2ea)
    for k in range(3):
        y0 = 3 + k * 16
        c.rect(3, y0, 19, y0 + 13, 0x8ab8e8)
        c.rect(3, y0, 19, y0 + 2, 0xa8d0f4)
        px(c, ['.#....#.', '########', '#o####o#', '##.##.##', '.######.', '..####..'], 7, y0 + 4,
           {'#': [0x8a5a38, 0xa86a40, 0x7a4a30][k], 'o': INK})
        c.rect(10, y0 + 8, 12, y0 + 9, INK)
    c.outline_alpha(0x8a8070, 1.0)
    c.quantize(10)
    yield 'resort_strip', c

    # ------------------------------------------------------------------ crescent moon (outhouse door)
    c = T.card(18, 18, 57)
    for y in range(18):
        for x in range(18):
            r1 = math.hypot(x + 0.5 - 8, y + 0.5 - 9)
            r2 = math.hypot(x + 0.5 - 11.5, y + 0.5 - 7)
            if r1 <= 7.6 and r2 > 6.2:
                c.rect(x, y, x + 1, y + 1, 0x2a1a14 if r2 > 7.2 else 0x4a3424)
    c.quantize(4)
    yield 'resort_moon', c

    # ------------------------------------------------------------------ first aid: cross badge + bare red cross
    c = T.card(28, 28, 58)
    c.rect(1, 1, 27, 27, 0xf6f2ea)
    c.rect(1, 1, 27, 3, 0xffffff)
    c.rect(1, 24, 27, 27, 0xd8d0c4)
    c.rect(10, 4, 18, 24, 0xd23a2e); c.rect(4, 10, 24, 18, 0xd23a2e)
    c.rect(10, 4, 18, 6, 0xe85a46); c.rect(4, 10, 10, 12, 0xe85a46); c.rect(18, 10, 24, 12, 0xe85a46)
    c.rect(16, 6, 18, 24, 0xa82a22)
    c.outline_alpha(0x5a1a10, 1.0)
    c.quantize(8)
    yield 'resort_cross', c
    c = T.card(40, 40, 59)
    c.rect(14, 2, 26, 38, 0xd23a2e); c.rect(2, 14, 38, 26, 0xd23a2e)
    c.rect(14, 2, 26, 4, 0xe85a46); c.rect(2, 14, 14, 16, 0xe85a46); c.rect(26, 14, 38, 16, 0xe85a46)
    for _ in range(30):
        c.dab(c.r(3, 37), c.r(3, 37), c.r(0.6, 1.2), 0xb8302a, alpha=0.7)
    c.clear(0, 0, 14, 14); c.clear(26, 0, 40, 14); c.clear(0, 26, 14, 40); c.clear(26, 26, 40, 40)
    c.clear(0, 0, 40, 2); c.clear(0, 38, 40, 40); c.clear(0, 0, 2, 40); c.clear(38, 0, 40, 40)
    c.quantize(6)
    yield 'resort_redcross', c

    # ------------------------------------------------------------------ thermometer (sauna)
    c = T.card(12, 46, 60)
    c.rect(3, 1, 9, 40, 0xf6f2ea); c.rect(3, 1, 9, 3, 0xffffff)
    c.dab(6, 40, 4.5, 0xd23a2e)
    c.rect(5, 6, 7, 40, 0xd23a2e)
    c.rect(5, 6, 6, 40, 0xe85a46)
    for y in range(8, 36, 5):
        c.rect(3, y, 5, y + 1, 0x6a6a70)
    c.outline_alpha(0x2a2a30, 1.0)
    c.quantize(8)
    yield 'resort_thermo', c

    # ------------------------------------------------------------------ ice cream cone sign
    c = T.card(28, 42, 61)
    c.poly([(5, 16), (23, 16), (14, 41)], 0xd8a050)
    for k in range(-30, 30, 5):
        c.line(5 + k, 16, 25 + k, 41, 0xb8823a, width=1)
        c.line(23 - k, 16, 3 - k, 41, 0xb8823a, width=1)
    c.clear(0, 0, 28, 16)
    for y in range(16, 42):  # trim the waffle lines back to the cone
        for x in range(28):
            if not (abs(x + 0.5 - 14) <= (41 - y) * 9 / 25 + 0.6):
                c.clear(x, y, x + 1, y + 1)
    c.dab(14, 11, 9.5, 0xf8a8c8)
    c.dab(11, 8, 5, 0xfcc8dc)
    c.rect(4, 15, 25, 18, 0xf8a8c8)
    c.dab(15, 2.5, 2.2, 0xd23a2e)
    c.rect(15, 1, 16, 2, 0xffffff)
    c.outline_alpha(0x5a2a34, 1.0)
    c.quantize(10)
    yield 'resort_cone', c

    # ------------------------------------------------------------------ folded newspaper (bench)
    c = T.card(26, 18, 62)
    c.rect(1, 1, 25, 17, 0xe8e4d8)
    c.rect(13, 1, 25, 17, 0xd8d4c8)
    c.rect(3, 3, 11, 5, INK)
    for y in (7, 9, 11, 13):
        c.rect(3, y, 11, y + 1, 0x8a8680)
        c.rect(15, y - 3, 23, y - 2, 0x8a8680)
    c.rect(15, 12, 22, 16, 0x8ab8e8)
    c.outline_alpha(0x6a6660, 1.0)
    c.quantize(8)
    yield 'resort_paper', c

    # ------------------------------------------------------------------ shelves of folded towels
    TW = [0xf06a8a, 0x5ab0e8, 0xf2c230, 0x6ac87a, 0xb48aff]
    c = T.card(72, 34, 63)
    for s in range(2):
        for k in range(4):
            col = TW[(s * 4 + k) % 5]
            x0, y0 = 2 + k * 17, 2 + s * 16
            c.rect(x0, y0, x0 + 15, y0 + 13, col)
            c.rect(x0, y0, x0 + 15, y0 + 2, sh(col, 1.2))
            c.rect(x0, y0 + 6, x0 + 15, y0 + 8, 0xffffff)
            c.rect(x0 + 12, y0, x0 + 15, y0 + 13, sh(col, 0.82))
            c.rect(x0, y0 + 13, x0 + 15, y0 + 14, sh(col, 0.6))
    c.outline_alpha(0x3a2a2a, 1.0)
    c.quantize(14)
    yield 'resort_towels', c

    # ------------------------------------------------------------------ postcards on a tray (top view)
    c = T.card(36, 20, 64)
    for k, col in enumerate((0xa8d8f0, 0xf6eedc, 0xf8c8a0, 0xb8e8b0, 0xf6eedc)):
        x0 = 2 + k * 6
        c.rect(x0, 2 + (k % 2) * 3, x0 + 9, 14 + (k % 2) * 3, col)
        c.rect(x0 + 1, 3 + (k % 2) * 3, x0 + 8, 8 + (k % 2) * 3, sh(col, 0.85))
    c.outline_alpha(0x4a3a30, 1.0)
    c.quantize(10)
    yield 'resort_postcards', c

    # ------------------------------------------------------------------ price plate: a coin and a 6
    c = T.card(30, 20, 65)
    c.rect(1, 1, 29, 19, 0xf6ecd0)
    c.rect(1, 1, 29, 3, 0xfff8e4)
    c.dab(9, 10, 5.5, 0xf2c23a)
    c.dab(8, 9, 3, 0xffe27a)
    c.rect(8, 7, 10, 13, 0xc8962a)
    txt(T, c, '6', 18, 5, 2, INK)
    c.outline_alpha(0x6a4424, 1.0)
    c.quantize(8)
    yield 'resort_price', c

    # ------------------------------------------------------------------ grass tufts (bases)
    for k in range(2):
        c = T.card(36, 18, 70 + k)
        for _ in range(16):
            x = c.r(4, 32)
            hgt = c.r(7, 16)
            a = -math.pi / 2 + c.r(-0.55, 0.55)
            col = c.pick([0x5a9a3a, 0x6aaa44, 0x4a8a34, 0x7ab84c])
            c.stroke(x, 17.5, a, hgt, c.pick([2, 2.5, 3]), col, taper=0.8)
        for _ in range(5):
            x = c.r(6, 30)
            c.stroke(x, 17.5, -math.pi / 2 + c.r(-0.4, 0.4), c.r(6, 11), 2, 0x9ac85a, taper=0.9)
        if k:
            c.dab(10, 6, 2, 0xf6f2ea); c.dab(10, 6, 0.8, 0xf2c230)
            c.dab(26, 8, 2, 0xf2c230)
        c.outline_alpha(0x23301a, 1.0)
        c.quantize(8)
        yield 'resort_tuft_%d' % k, c

    # ------------------------------------------------------------------ striped deck-chair canvas
    c = T.card(32, 40, 66)
    for x in range(32):
        col = 0xd23a2e if (x // 4) % 2 == 0 else 0xf6f2ea
        c.rect(x, 0, x + 1, 40, col)
    for _ in range(40):
        c.stroke(c.r(0, 32), c.r(0, 40), math.pi / 2 + c.r(-0.05, 0.05), c.r(4, 12), 1, 0x000000, alpha=0.06)
    c.rect(0, 0, 32, 2, 0xa82a22)
    c.rect(0, 38, 32, 40, 0xa82a22)
    c.quantize(8)
    yield 'resort_canvas', c

    # ================================================================== appended (keep order)
    yield 'resort_n4', T.sign('4', board=(0xf6ecd0, 0xeee2c4, 0xfaf2dc), edge=0xa87820, ink=ink(0x2a1a14, 0x4a3a30, 0x1a100a),
                              outline=0xf6ecd0, seed=44, nails=False, pad=10)

    # ------------------------------------------------------------------ beaver works (appended)
    def plank_board(c, w, h, cols, frame):
        for y in range(0, h, 6):
            col = c.jitter(c.pick(cols), 0.04)
            c.rect(0, y, w, min(h, y + 6), col)
            c.rect(0, y, w, y + 1, sh(col, 0.8), alpha=0.8)
        for _ in range(w):
            c.stroke(c.r(0, w), c.r(1, h - 1), c.r(-0.02, 0.02), c.r(4, 14), 1, sh(cols[0], c.pick([0.86, 1.1])), alpha=0.5)
        c.rect(0, 0, w, 2, frame); c.rect(0, h - 2, w, h, frame); c.rect(0, 0, 2, h, frame); c.rect(w - 2, 0, w, h, frame)

    CARROT = ['....gg', '...g.g', '..oo..', '.ooo..', 'ooo...', 'oo....', 'o.....']
    # SNACK / BAR board (the voxel bar:sign, twice the pixels): chewed top edge, carrot
    c = T.card(72, 34, 71)
    plank_board(c, 72, 32, (0x8a5a32, 0x74482a, 0x9a6a3a), 0x4a2a16)
    c.rect(0, 32, 72, 34, 0x4a2a16)
    for x in (12, 38, 56):  # beaver-chewed top edge
        c.clear(x, 0, x + 4, 2); c.clear(x + 1, 2, x + 3, 3)
    c.clear(0, 0, 2, 2); c.clear(70, 0, 72, 2)
    txt(T, c, 'SNACK', 7, 5, 2, 0x3a2010); txt(T, c, 'SNACK', 6, 4, 2, 0xf6ecd0)
    txt(T, c, 'BAR', 15, 19, 2, 0x3a2010); txt(T, c, 'BAR', 14, 18, 2, 0xf6c840)
    px(c, [r.replace('o', 'O').replace('g', 'G') for r in CARROT], 50, 15, {'O': 0xf07a1a, 'G': 0x5ab040})
    c.rect(48, 26, 49, 28, 0xf6c840)
    c.quantize(10)
    yield 'resort_snackbar', c
    # happy beaver + carrot pictogram (bar:picto)
    c = T.card(32, 18, 72)
    c.rect(2, 2, 15, 16, 0x8c5530); c.rect(1, 4, 16, 14, 0x8c5530); c.rect(2, 1, 4, 3, 0x8c5530); c.rect(13, 1, 15, 3, 0x8c5530)
    c.rect(4, 6, 6, 8, 0x1a1010); c.rect(11, 6, 13, 8, 0x1a1010); c.rect(4, 6, 5, 7, 0xffffff); c.rect(11, 6, 12, 7, 0xffffff)
    c.rect(6, 10, 11, 12, 0x3a2224); c.rect(6, 12, 8, 15, 0xfff8e8); c.rect(9, 12, 11, 15, 0xfff8e8)
    c.rect(2, 10, 4, 12, 0xe8968a); c.rect(13, 10, 15, 12, 0xe8968a)
    c.rect(18, 8, 22, 10, 0xf6ecd0); c.rect(19, 7, 21, 11, 0xf6ecd0)
    px(c, ['..gg', '.oog', 'ooo.', 'oo..', 'o...'], 25, 5, {'o': 0xf07a1a, 'g': 0x5ab040})
    c.outline_alpha(0x2a1a10, 1.0)
    yield 'resort_picto', c
    # TIPS label
    c = T.card(34, 14, 73)
    c.rect(0, 0, 34, 14, 0xf2ead6); c.rect(0, 0, 34, 1, 0xb8a888); c.rect(0, 13, 34, 14, 0xb8a888)
    c.rect(0, 0, 1, 14, 0xb8a888); c.rect(33, 0, 34, 14, 0xb8a888)
    txt(T, c, 'TIPS', 2, 2, 2, 0x2a6a3a)
    yield 'resort_tips', c
    # WOOD sign (garage), BUNKS, NOW HIRING (tent board)
    yield 'resort_wood', T.sign('WOOD', board=(0xf6ecd0, 0xeee2c4, 0xfaf2dc), edge=0x8a5a32, ink=RED_INK, outline=0x5a1a10, seed=74)
    yield 'resort_bunks', T.sign('BUNKS', board=(0xd4a46a, 0xc89a60, 0xdcae74), edge=0x6a4424, ink=ink(0x2a1a14, 0x4a3a30, 0x1a100a),
                                 outline=0xf0dcaa, seed=75)
    yield 'resort_hiring', T.sign('NOW HIRING', board=(0xf6ecd0, 0xeee2c4, 0xfaf2dc), edge=0x6a4424, ink=RED_INK, outline=0x5a1a10, seed=76)
    # help-wanted poster (twice the old pixels, read at 88 texels / unit): NOW / HIRING, a beaver doodle,
    # coloured pins, tear-off tabs
    c = T.card(88, 88, 77)
    c.rect(4, 0, 84, 70, 0xf6eedc)
    for _ in range(60):
        c.dab(c.r(6, 82), c.r(2, 68), 1.2, 0xe6dcc0, alpha=0.5)
    for x in range(8, 81, 8):
        c.rect(x, 70, x + 6, 86, 0xf2e6c8); c.rect(x + 2, 72, x + 4, 84, 0xd8c8a0)
    txt(T, c, 'NOW', 24, 6, 4, 0x6a1a14); txt(T, c, 'NOW', 22, 4, 4, 0xc8342a)
    txt(T, c, 'HIRING', 10, 30, 3, 0x2a1a14)
    B = 0x8a5530
    c.rect(34, 50, 54, 66, B); c.rect(32, 52, 56, 64, B); c.rect(34, 47, 38, 51, B); c.rect(50, 47, 54, 51, B)
    c.rect(38, 54, 41, 57, 0x1a1010); c.rect(47, 54, 50, 57, 0x1a1010); c.rect(42, 58, 46, 60, 0x3a2224)
    c.rect(42, 60, 44, 64, 0xffffff); c.rect(44, 60, 46, 64, 0xffffff)
    for x in (6, 76):
        c.rect(x, 2, x + 6, 8, 0xd23a2e); c.rect(x + 1, 3, x + 3, 5, 0xffa090)
    c.rect(4, 0, 84, 1, 0xc8b890, alpha=0.8); c.rect(4, 69, 84, 70, 0xc8b890, alpha=0.8)
    c.quantize(10)
    yield 'resort_poster', c

    # ------------------------------------------------------------------ contraptions (appended)
    # DO NOT / EAT! header board of the tag rack (paper, brown frame, red letters)
    c = T.card(92, 58, 81)
    c.rect(0, 0, 92, 58, 0xf6eedc)
    for _ in range(40):
        c.dab(c.r(3, 89), c.r(3, 55), 1.0, 0xe6dcc0, alpha=0.5)
    c.rect(0, 0, 92, 3, 0x8a5a32); c.rect(0, 55, 92, 58, 0x8a5a32); c.rect(0, 0, 3, 58, 0x8a5a32); c.rect(89, 0, 92, 58, 0x8a5a32)
    txt(T, c, 'DO NOT', 9, 7, 3, 0x6a1a14); txt(T, c, 'DO NOT', 8, 6, 3, 0xd23a2e)
    eat = 'EAT!' if '!' in T.FONT else 'EAT'
    txt(T, c, eat, 21, 32, 3, 0x6a1a14); txt(T, c, eat, 20, 31, 3, 0xd23a2e)
    if '!' not in T.FONT:
        for (x, y) in ((66, 31), (66, 34), (66, 37), (66, 43)):
            c.rect(x + 1, y + 1, x + 4, y + 4, 0x6a1a14); c.rect(x, y, x + 3, y + 3, 0xd23a2e)
    yield 'resort_donoteat', c
    # white panel with an orange fish (feed silo front)
    c = T.card(40, 24, 82)
    c.rect(0, 0, 40, 24, 0xe8e4dc); c.rect(2, 2, 38, 22, 0xfaf8f2)
    px(c, ['....####....##', '....####....##', '..########..##', '..########..##', '####o#########', '####o#########',
           '..########..##', '..########..##', '....####....##', '....####....##'], 6, 7, {'#': 0xf08a3a, 'o': 0x1a1a1a})
    c.rect(8, 9, 12, 11, 0xffb070)
    yield 'resort_fishpanel', c
    # shovel sign over the shed door (paper, a brown shovel, two tacks)
    c = T.card(30, 18, 83)
    c.rect(0, 0, 30, 18, 0xf6eedc); c.rect(0, 0, 30, 1, 0xc8b890); c.rect(0, 17, 30, 18, 0xc8b890)
    px(c, ['..........###', '..........###', '.......###...', '.......###...', '....###......', '....###......',
           '####.........', '####.........', '###..........'], 8, 4, {'#': 0x8a5430})
    c.rect(2, 2, 4, 4, 0x9aa4ac); c.rect(26, 2, 28, 4, 0x9aa4ac)
    yield 'resort_shovelsign', c
