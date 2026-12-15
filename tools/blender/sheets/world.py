"""The world helper's card sheet (v34 world): signs and painted details for the world's own buildings
(bear office, landmarks, NPC homes, quarry, dig / dive camps) and the industry / power / storage builds.

    <bvenv python> tools/blender/textures.py --sheet world     -> tex/cards_world.png + .json

APPEND ONLY: cards pack in order and the models bake their UVs from the json.
Signs: T.sign() in the game's chunky font. Machine labels use S=5 or 6 (the voxel letters were
0.05 a font pixel; at 96 texels / unit S=5 is the same size, still crisp).
"""
SIZE = (512, 1024)

CREAM_BOARD = (0xf0d8a0, 0xe8cf98, 0xf4dcaa)
WOOD_EDGE = 0x6a4424
RED_INK = (0xc8362c, 0xe85a46, 0x92241e)
DARK_INK = (0x3a2a1a, 0x5a4430, 0x2a1c10)


def _hazard(T, w, h, seed):
    c = T.card(w, h, seed)
    for x in range(-h, w + h, 12):
        c.poly([(x, h), (x + 6, h), (x + 6 + h, 0), (x + h, 0)], 0xf2c230)
        c.poly([(x + 6, h), (x + 12, h), (x + 12 + h, 0), (x + 6 + h, 0)], 0x2a2a2e)
    for _ in range(w // 3):
        c.dab(c.r(0, w), c.r(0, h), c.r(0.6, 1.4), c.pick([0x8a6a3a, 0x3a3a3e, 0xd8a820]), alpha=0.6)
    c.rect(0, 0, w, 1, 0x1a1a1e)
    c.rect(0, h - 1, w, h, 0x1a1a1e)
    c.quantize(8)
    return c


def _gauge(T, seed, face=0xf4eedc, rim=0xc89a3a):
    c = T.card(24, 24, seed)
    c.rect(4, 1, 20, 23, rim); c.rect(1, 4, 23, 20, rim); c.rect(2, 2, 22, 22, rim)
    c.rect(4, 3, 20, 21, face); c.rect(3, 4, 21, 20, face)
    for (x, y) in ((6, 12), (8, 7), (12, 5), (16, 7), (18, 12)):
        c.rect(x - 0.5, y - 0.5, x + 0.5, y + 0.5, 0x2a2a30)
    c.rect(16, 14, 18, 16, 0xc8362c)
    c.line(12, 12, 17, 8, 0xc8362c, width=1.4)
    c.rect(11, 11, 13, 13, 0x2a2a30)
    c.rect(4, 3, 9, 4, 0xffffff, alpha=0.7)
    c.outline_alpha(0x23160e, 1.0)
    c.quantize(10)
    return c


def _vent(T, w, h, seed, col=0x5e6478):
    c = T.card(w, h, seed)
    c.fill(col)
    for y in range(3, h - 2, 4):
        c.rect(3, y, w - 3, y + 2, 0x26262c)
        c.rect(3, y + 2, w - 3, y + 3, 0xbcc2d4, alpha=0.7)
    c.rect(0, 0, w, 1, 0x26262c); c.rect(0, h - 1, w, h, 0x26262c); c.rect(0, 0, 1, h, 0x26262c); c.rect(w - 1, 0, w, h, 0x26262c)
    for (x, y) in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
        c.rect(x, y, x + 1, y + 1, 0xbcc2d4)
    c.quantize(8)
    return c


def _solar(T, seed):
    c = T.card(84, 64, seed)
    c.fill(0xbcc2d4)
    for i in range(4):
        for j in range(3):
            x0, y0 = 4 + i * 20, 4 + j * 20
            c.rect(x0, y0, x0 + 18, y0 + 18, 0x24407a)
            c.rect(x0, y0, x0 + 18, y0 + 2, 0x3c66b0)
            c.rect(x0 + 8, y0, x0 + 9, y0 + 18, 0x7a90c0, alpha=0.8)
            c.rect(x0, y0 + 8, x0 + 18, y0 + 9, 0x7a90c0, alpha=0.8)
            if (i + j) % 3 == 0:
                c.line(x0 + 3, y0 + 15, x0 + 12, y0 + 3, 0xa8d0ff, width=1.2, alpha=0.7)
    c.rect(0, 0, 84, 2, 0xe8ecf4); c.rect(0, 62, 84, 64, 0x5e6478)
    c.quantize(10)
    return c


def _snacks(T, seed):
    c = T.card(48, 64, seed)
    c.fill(0x2a3040)
    cols = [0xe85a46, 0xf2c230, 0x4aa84a, 0x3c78c8, 0xf08a1a, 0xd86aa0, 0xf6e6b4]
    for r in range(4):
        y = 3 + r * 15
        c.rect(2, y + 12, 46, y + 14, 0xbcc2d4)
        for k in range(4):
            x = 4 + k * 11
            col = c.pick(cols)
            c.rect(x, y + 2, x + 8, y + 12, col)
            c.rect(x, y + 2, x + 8, y + 4, 0xffffff, alpha=0.5)
            c.rect(x + 2, y + 6, x + 6, y + 8, 0xfff6d8, alpha=0.8)
    c.quantize(12)
    return c


def _crt(T, seed):
    c = T.card(32, 24, seed)
    c.fill(0x0e2a1c)
    for y in range(3, 21, 3):
        n = c.ri(6, 24)
        c.rect(3, y, 3 + n, y + 1, 0x8affc8)
    c.rect(22, 16, 26, 19, 0x8affc8)
    c.quantize(6)
    return c


def _board(T, seed):
    """a green circuit board with copper traces and black chips"""
    c = T.card(48, 32, seed)
    c.fill(0x2e7a34)
    for _ in range(14):
        x, y = c.ri(2, 44), c.ri(2, 28)
        c.rect(x, y, x + c.ri(4, 16), y + 1, 0xe8945a)
        c.rect(x, y, x + 1, y + c.ri(3, 9), 0xe8945a)
    for (x, y, w, h) in ((6, 6, 10, 7), (24, 14, 14, 9), (36, 4, 7, 6)):
        c.rect(x, y, x + w, y + h, 0x24242a)
        for k in range(x + 1, x + w, 2):
            c.rect(k, y - 1, k + 1, y, 0xd8d8d8)
            c.rect(k, y + h, k + 1, y + h + 1, 0xd8d8d8)
    c.outline_alpha(0x1a3a1c, 1.0)
    c.quantize(8)
    return c


def cards(T):
    # ---------------------------------------------------------------- the bear office
    hold = dict(board=(0x2a3350, 0x2e3858, 0x26304a), edge=0x161c2c, ink=(0xfff6d8, 0xffffff, 0xe8d8a8))
    yield 'world_holdings', T.sign('HOLDINGS', **hold)
    yield 'world_holdings_glow', T.sign('HOLDINGS', glow=True, **hold)
    yield 'world_bearst', T.sign('BEAR ST.', board=None, ink=(0xff5a4a, 0xffb0a0, 0xc83a2e), outline=0x3a0e0a)
    yield 'world_bearst_glow', T.sign('BEAR ST.', board=None, ink=(0xff6a50, 0xffc8b0, 0xe8402e), outline=0x5a120c, wear=0)  # red neon (same size as glow=True)
    # ---------------------------------------------------------------- quarry, camps
    plank = dict(board=CREAM_BOARD, edge=WOOD_EDGE)
    yield 'world_bearmine', T.sign('BEAR MINE', S=6, ink=RED_INK, **plank)
    yield 'world_keepout', T.sign('KEEP OUT', S=5, ink=RED_INK, **plank)
    yield 'world_flint', T.sign('FLINT', S=6, ink=DARK_INK, **plank)
    # ---------------------------------------------------------------- industry / storage labels
    steel = dict(board=(0x8c92aa, 0x9298b0, 0x868ca4), edge=0x3a3a42)
    yield 'world_shop', T.sign('SHOP', S=5, ink=(0xf2f0ea, 0xffffff, 0xc8c4b8), board=(0x2a5a9a, 0x2e609e, 0x285494), edge=0x1a2a4a)
    yield 'world_mk', T.sign('MK2', S=5, ink=RED_INK, **steel)
    yield 'world_snax', T.sign('SNAX', S=6, ink=RED_INK, board=(0xf2f0ea, 0xece8de, 0xf6f4ee), edge=0x92241e)
    yield 'world_air', T.sign('AIR', S=5, ink=(0x2e7a34, 0x4aa84a, 0x1e5a24), board=(0xf2f0ea, 0xece8de, 0xf6f4ee), edge=0x3a3a42)
    yield 'world_chips', T.sign('CHIPS', S=5, ink=(0x8affc8, 0xd0ffe8, 0x4ac88a), board=(0x24242a, 0x2a2a30, 0x202026), edge=0x101014)
    yield 'world_chips_glow', T.sign('CHIPS', S=5, glow=True, board=None)
    yield 'world_stores', T.sign('STORES', S=6, ink=RED_INK, **plank)
    yield 'world_coal', T.sign('COAL', S=5, ink=(0x2a2a30, 0x4a4a52, 0x1a1a1e), board=(0xf2c230, 0xe8b828, 0xf6ca40), edge=0x2a2a2e)
    yield 'world_oreshed', T.sign('ORE SHED', S=6, ink=RED_INK, **plank)
    # ---------------------------------------------------------------- painted machine details
    yield 'world_hazard', _hazard(T, 96, 12, 3)
    yield 'world_gauge', _gauge(T, 4)
    yield 'world_vent', _vent(T, 32, 24, 5)
    yield 'world_solar', _solar(T, 6)
    yield 'world_snacks', _snacks(T, 7)
    yield 'world_crt', _crt(T, 8)
    yield 'world_board', _board(T, 9)


# ==================================================================== appended: the office (v34 world)
def _bay(T, seed, lit_p=0.72):
    """one bay of the office tower: three windows (2.25 x 0.73 units at 96 / unit), warm lit rooms or dark
    panes with a sky glint; blinds, a desk lamp, a plant; dark mullions between them"""
    c = T.card(216, 70, seed)
    c.fill(0x4a4a52)
    for k in range(3):
        x0 = 6 + k * 70
        lit = c.r() < lit_p
        if lit:
            c.rect(x0, 6, x0 + 62, 64, c.jitter(0xffe2a0, 0.05))
            c.rect(x0, 6, x0 + 62, 12, 0xfff0c8)
            kind = c.ri(0, 3)
            if kind == 0:  # blinds half down
                for y in range(8, 30, 4):
                    c.rect(x0, y, x0 + 62, y + 2, 0xe8c078)
            elif kind == 1:  # a desk, a lamp
                c.rect(x0 + 8, 46, x0 + 54, 50, 0x8a5a30)
                c.rect(x0 + 40, 36, x0 + 44, 46, 0x3a3a3e)
                c.rect(x0 + 36, 32, x0 + 48, 36, 0x3a8a4a)
            elif kind == 2:  # a potted plant
                c.rect(x0 + 10, 50, x0 + 20, 64, 0xc8703e)
                for (dx, dy) in ((14, 40), (10, 44), (19, 43), (15, 34), (22, 38)):
                    c.dab(x0 + dx, dy, 4, 0x3f7a31)
            else:  # a bear silhouette at a desk
                c.rect(x0 + 22, 34, x0 + 38, 52, 0x6a4a3a)
                c.rect(x0 + 24, 26, x0 + 36, 36, 0x6a4a3a)
                c.rect(x0 + 23, 25, x0 + 26, 28, 0x6a4a3a); c.rect(x0 + 34, 25, x0 + 37, 28, 0x6a4a3a)
                c.rect(x0 + 6, 50, x0 + 56, 54, 0x8a5a30)
        else:
            c.rect(x0, 6, x0 + 62, 64, 0x5a6270)
            c.line(x0 + 6, 58, x0 + 30, 10, 0x8a96a8, width=3)
            c.line(x0 + 26, 62, x0 + 50, 14, 0x7a8698, width=2)
        c.rect(x0 + 30, 6, x0 + 32, 64, 0x3a3a40)  # mullion
        c.rect(x0, 34, x0 + 62, 36, 0x3a3a40)  # transom
        c.rect(x0, 62, x0 + 62, 64, 0x2a2a30)
    c.quantize(18)
    return c


def _flag_ca(T, seed):
    """the Canadian flag of the office roof (96 x 48): red bars, white square, a pixel maple leaf"""
    c = T.card(96, 48, seed)
    c.fill(0xf6f4f0)
    c.rect(0, 0, 24, 48, 0xd52b1e)
    c.rect(72, 0, 96, 48, 0xd52b1e)
    leaf = ['......#.......', '.....###......', '..#..###..#...', '..##.###.##...', '#############.',
            '.###########..', '..#########...', '...#######....', '..#########...', '......#.......', '......#.......']
    for r, row in enumerate(leaf):
        for k, ch in enumerate(row):
            if ch == '#':
                c.rect(35 + k * 2, 8 + r * 3, 37 + k * 2, 11 + r * 3, 0xd52b1e)
    for x in range(0, 96, 3):
        c.rect(x, 0, x + 1, 48, 0x000000, alpha=0.05)
    c.rect(0, 0, 96, 2, 0xffffff, alpha=0.4)
    c.quantize(6)
    return c


_cards0 = cards


def cards(T):  # noqa: F811  (append-only: the first block, then the office cards)
    yield from _cards0(T)
    yield 'world_bay_a', _bay(T, 21)
    yield 'world_bay_b', _bay(T, 22)
    yield 'world_bay_c', _bay(T, 23, 0.5)
    yield 'world_flag_ca', _flag_ca(T, 24)


def _clock(T, seed):
    """the office clock face (64 x 64): an octagon of cream enamel, hour blocks, a brass maker's plate"""
    c = T.card(64, 64, seed)
    oc = [(20, 1), (44, 1), (63, 20), (63, 44), (44, 63), (20, 63), (1, 44), (1, 20)]
    c.poly(oc, 0x30343a)
    c.poly([(22, 5), (42, 5), (59, 22), (59, 42), (42, 59), (22, 59), (5, 42), (5, 22)], 0xf4f0e6)
    import math
    for k in range(12):
        a = math.radians(k * 30)
        x, y = 32 + math.sin(a) * 22, 32 - math.cos(a) * 22
        s = 3 if k % 3 == 0 else 2
        c.rect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, 0x30343a)
    c.rect(27, 41, 37, 44, 0xd8a838)
    c.rect(8, 8, 20, 10, 0xffffff, alpha=0.5)
    c.quantize(8)
    return c


_cards1 = cards


def cards(T):  # noqa: F811
    yield from _cards1(T)
    yield 'world_clock', _clock(T, 25)
    yield 'world_roof', _roof(T, 26)
    # a tiling texture (not a card): Hazel's pink roof slabs -> tex/world_shingles_pink.png
    T.slabs('world_shingles_pink', (0xe87890, 0xc85a74, 0xf8a0b4, 0x6a2a3a), 31)


def _roof(T, seed):
    """tar-and-gravel roof patch with seams (96 x 96), for the office's flat roof"""
    c = T.card(96, 96, seed)
    c.fill(0x8a8680)
    for _ in range(700):
        c.dab(c.r(0, 96), c.r(0, 96), c.r(0.5, 1.2), c.pick([0x9a968e, 0x7a766e, 0xa8a49a, 0x6e6a64]))
    for y in (0, 32, 64):
        c.rect(0, y, 96, y + 2, 0x5e5a56)
        c.rect(0, y + 2, 96, y + 3, 0xb4b0a8, alpha=0.6)
    c.quantize(8)
    return c


_cards2 = cards


def cards(T):  # noqa: F811  (append-only: the world-building batch 2 signs)
    yield from _cards2(T)
    paper = dict(board=(0xf2ead6, 0xece2cc, 0xf6f0e0), edge=0x4a3020)
    yield 'world_lab', T.sign('LAB', S=5, ink=(0xc8302a, 0xe85a48, 0x8a1e1a), **paper)
    yield 'world_dive', T.sign('DIVE', S=5, ink=(0xf6f2ea, 0xffffff, 0xc8c4b8), board=(0x24324e, 0x2a3a5a, 0x202c46), edge=0xe8c050)
    yield 'world_pips', T.sign("PIP'S", S=4, ink=(0x3a2414, 0x5a3a22, 0x24160c), outline=0xd8b888, board=None, wear=0)
    yield 'world_lumber', T.sign('LUMBER', S=4, ink=(0x3a2414, 0x5a3a22, 0x24160c), outline=0xd8b888, board=None, wear=0)


_cards3 = cards


def cards(T):  # noqa: F811  (append-only: batch 3, the quarry canteen)
    yield from _cards3(T)
    yield 'world_lunch', T.sign('LUNCH', S=5, ink=(0xf2f0e6, 0xffffff, 0xc8c8bc), outline=0x141a18,
                                board=(0x2a3a34, 0x2e403a, 0x26342e), edge=0x6a4428, wear=8)
